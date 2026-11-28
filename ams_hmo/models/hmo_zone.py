from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import email_normalize


class HmoZone(models.Model):
    _name = 'hmo.zone'
    _description = 'HMO Zone'
    _order = 'name'

    name = fields.Char(string='Zone', required=True)
    active = fields.Boolean(default=True)

    zonal_manager_id = fields.Many2one(
        'res.users', string='Zonal Manager',
        help='Manager responsible for all hospitals in this zone.')
    other_email_ids = fields.One2many(
        'hmo.other.email', 'zone_id', string='Other Emails',
        help='Extra addresses for this zone. All of them are emailed, and they are '
             'also used when the zonal manager has no email address on their contact.')

    notify_to = fields.Selection([
        ('account_manager', 'Send email to Other Emails'),
        ('zonal_manager', 'Send email to Zonal Manager'),
        ('both', 'Both'),
    ], string='Notify', required=True, default='both',
        help='Who gets emailed when a hospital in this zone sends an authorization request.')

    hospital_ids = fields.One2many('res.partner', 'zone_id', string='Hospitals')
    hospital_count = fields.Integer(compute='_compute_hospital_count')

    _name_uniq = models.Constraint('UNIQUE(name)', 'A zone with this name already exists.')

    @api.depends('hospital_ids')
    def _compute_hospital_count(self):
        for zone in self:
            zone.hospital_count = len(zone.hospital_ids)

    @api.constrains('notify_to', 'zonal_manager_id', 'other_email_ids')
    def _check_recipients(self):
        for zone in self:
            if zone.notify_to in ('zonal_manager', 'both') and not zone.zonal_manager_id:
                raise ValidationError(_("Zone '%s' notifies the zonal manager, but none is set.") % zone.name)
            if zone.notify_to in ('account_manager', 'both') and not zone.other_email_ids.filtered('active'):
                raise ValidationError(_("Zone '%s' notifies its other emails, but none is added.") % zone.name)

    def _get_notification_recipients(self):
        """Who to email for this zone, according to its Notify setting.

        Returns (partners, emails, names): partners are res.partner records,
        emails are plain addresses, names describe them for the chatter note.
        If the zonal manager's contact has no email, the zone's other
        emails are used instead.
        """
        self.ensure_one()
        partners = self.env['res.partner']
        account_emails = []
        for rec in self.other_email_ids.filtered('active'):
            email = email_normalize(rec.email or '')
            if email and email not in account_emails:
                account_emails.append(email)
        account_names = list(account_emails)

        emails, names = [], []
        use_account_managers = self.notify_to in ('account_manager', 'both')
        if self.notify_to in ('zonal_manager', 'both') and self.zonal_manager_id:
            manager_partner = self.zonal_manager_id.partner_id
            if manager_partner.email:
                partners |= manager_partner
            else:
                use_account_managers = True   # fallback
        if use_account_managers:
            emails, names = account_emails, account_names

        return partners, emails, partners.mapped('name') + names

    def action_view_hospitals(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Hospitals in %s') % self.name,
            'res_model': 'res.partner',
            'view_mode': 'list,form',
            'domain': [('zone_id', '=', self.id)],
            'context': {'default_zone_id': self.id},
        }
