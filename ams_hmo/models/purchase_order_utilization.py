from datetime import datetime, time, timedelta

from odoo import _, api, fields, models

# Claims that count as "used" (approved / done).
USED_STATES = ('purchase', 'done')
# Claims still being processed: shown separately, not yet counted as used.
PENDING_STATES = ('draft claim', 'submitted', 'sent', 'to approve')


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    # Utilization is the amount the enrollee has claimed within their policy
    # period (policy_start_date -> end_date, open-ended when there is no end
    # date). It does not depend on a plan limit, so unlimited plans work too.
    util_policy_active = fields.Boolean(
        string='Has Policy Period', compute='_compute_utilization',
        help='The enrollee has a policy start date, so utilization can be calculated.')
    util_period_start = fields.Date(string='Policy Start', compute='_compute_utilization')
    util_period_end = fields.Date(string='Policy End', compute='_compute_utilization')
    util_used = fields.Monetary(string='Utilized', compute='_compute_utilization',
                                currency_field='currency_id',
                                help='Approved and done claims for this enrollee within the policy '
                                     'period, excluding this claim.')
    util_used_count = fields.Integer(string='Approved Claims', compute='_compute_utilization')
    util_pending = fields.Monetary(string='Pending Claims', compute='_compute_utilization',
                                   currency_field='currency_id',
                                   help='Claims still being processed within the policy period, '
                                        'excluding this claim. Not yet counted as utilized.')
    util_pending_count = fields.Integer(string='Pending Claim Count', compute='_compute_utilization')
    util_total_after = fields.Monetary(string='Utilized Incl. This Claim', compute='_compute_utilization',
                                       currency_field='currency_id',
                                       help='Utilized amount plus this claim.')

    @api.depends('enrollee_id', 'amount_total',
                 'enrollee_id.policy_start_date', 'enrollee_id.end_date')
    def _compute_utilization(self):
        Order = self.env['purchase.order'].sudo()
        for order in self:
            vals = {
                'util_policy_active': False, 'util_period_start': False, 'util_period_end': False,
                'util_used': 0.0, 'util_used_count': 0,
                'util_pending': 0.0, 'util_pending_count': 0,
                'util_total_after': 0.0,
            }
            start, end = order._util_policy_period()
            if start:
                domain = order._util_claims_domain(start, end)
                used, used_count = Order._read_group(
                    domain + [('state', 'in', USED_STATES)],
                    aggregates=['amount_total:sum', '__count'])[0]
                pending, pending_count = Order._read_group(
                    domain + [('state', 'in', PENDING_STATES)],
                    aggregates=['amount_total:sum', '__count'])[0]
                used = used or 0.0
                vals.update({
                    'util_policy_active': True,
                    'util_period_start': start,
                    'util_period_end': end,
                    'util_used': used,
                    'util_used_count': used_count,
                    'util_pending': pending or 0.0,
                    'util_pending_count': pending_count,
                    'util_total_after': used + order.amount_total,
                })
            order.update(vals)

    def _util_policy_period(self):
        """(start, end) of the enrollee's policy: policy_start_date to end_date.
        end is False when the policy has no end date (open-ended)."""
        self.ensure_one()
        enrollee = self.enrollee_id
        if not enrollee or not enrollee.policy_start_date:
            return False, False
        return enrollee.policy_start_date, enrollee.end_date or False

    def _util_claims_domain(self, start, end):
        self.ensure_one()
        domain = [
            ('enrollee_id', '=', self.enrollee_id.id),
            ('date_order', '>=', datetime.combine(start, time.min)),
        ]
        if end:
            domain.append(('date_order', '<', datetime.combine(end + timedelta(days=1), time.min)))
        if self._origin.id:
            domain.append(('id', '!=', self._origin.id))
        return domain

    def action_view_utilization_claims(self):
        self.ensure_one()
        start, end = self._util_policy_period()
        domain = self._util_claims_domain(start, end) if start else [('id', '=', 0)]
        return {
            'type': 'ir.actions.act_window',
            'name': _('Utilization: %s') % self.enrollee_id.display_name,
            'res_model': 'purchase.order',
            'view_mode': 'list,form',
            'views': [
                (self.env.ref('hmo_management.view_claims_list').id, 'list'),
                (self.env.ref('hmo_management.view_claims_form').id, 'form'),
            ],
            'domain': domain + [('state', 'in', USED_STATES + PENDING_STATES)],
            'context': {'create': False},
        }
