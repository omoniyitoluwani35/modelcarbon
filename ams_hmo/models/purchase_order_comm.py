import logging

from odoo import _, models, Command

from .chatter_sync import SYNC_SKIP

_logger = logging.getLogger(__name__)

# state written by hmo_management buttons -> (decision, mail template)
DECISIONS = {
    'draft claim': ('approved', 'ams_hmo.mail_template_auth_approved'),   # Confirm PA Code
    'auth reject': ('rejected', 'ams_hmo.mail_template_auth_rejected'),   # Reject Auth. Request
}


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    # ------------------------------------------------------------------ item 3
    def write(self, vals):
        decided = self.browse()
        new_state = vals.get('state')
        if new_state in DECISIONS:
            # Only authorization requests that came from the provider portal.
            decided = self.filtered(lambda o: o.api_ref and o.state != new_state)
        res = super().write(vals)
        if decided:
            decided._hmo_email_decision(new_state)
        return res

    def _hmo_email_decision(self, state):
        decision, template_xmlid = DECISIONS[state]
        template = self.env.ref(template_xmlid, raise_if_not_found=False)
        if not template:
            return
        quiet = self.with_context(**{SYNC_SKIP: True}).sudo()
        for order in quiet:
            hospital = order.partner_id
            if not hospital.email:
                order.message_post(
                    body=_("Hospital %s has no email address, so the %s decision was not emailed.",
                           hospital.name or '', decision),
                    subtype_xmlid='mail.mt_note')
                continue
            try:
                with self.env.cr.savepoint():
                    template.sudo().send_mail(
                        order.id, email_values={'recipient_ids': [Command.set(hospital.ids)]})
                    order.message_post(
                        body=_("%(decision)s decision emailed to %(hospital)s (%(email)s).",
                               decision=decision.capitalize(), hospital=hospital.name,
                               email=hospital.email),
                        subtype_xmlid='mail.mt_note')
            except Exception:
                _logger.exception("Could not email %s decision for %s", decision, order.display_name)

    # ------------------------------------------------------------------ item 4
    def message_post(self, **kwargs):
        message = super().message_post(**kwargs)
        if (len(self) == 1 and not self.env.context.get(SYNC_SKIP)
                and self.api_ref and message.message_type == 'comment'):
            self.env['hmo.chatter.sync'].push_message(self, message, self.api_ref)
        return message
