import logging

from odoo import _, api, models, Command

_logger = logging.getLogger(__name__)


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        # Auth requests pushed from the provider portal carry api_ref
        # (set by hmo_integration's /api/post_request and /api/post_one_request).
        orders.filtered('api_ref')._hmo_zone_notify_auth_request()
        return orders

    def _hmo_zone_notify_auth_request(self):
        """Email the claims staff of each request's hospital zone.

        Never raises: a mail problem must not break the portal push.
        """
        template = self.env.ref('ams_hmo.mail_template_zone_auth_request', raise_if_not_found=False)
        if not template:
            return
        for order in self:
            hospital = order.partner_id
            zone = hospital.zone_id or hospital.commercial_partner_id.zone_id
            if not zone:
                continue
            partners, emails, names = zone._get_notification_recipients()
            if not partners and not emails:
                _logger.warning("Zone %s has no email to notify for %s", zone.name, order.display_name)
                continue
            try:
                with self.env.cr.savepoint():
                    template.sudo().send_mail(
                        order.id,
                        email_values={
                            'recipient_ids': [Command.set(partners.ids)],
                            'email_to': ', '.join(emails),
                        },
                    )
                    # Internal staff note: never copy it to the provider portal.
                    order.sudo().with_context(hmo_chatter_sync_skip=True).message_post(
                        body=_("Zone %(zone)s notified: %(names)s",
                               zone=zone.name, names=", ".join(names)),
                        subtype_xmlid='mail.mt_note',
                    )
            except Exception:
                _logger.exception("Zone auth request notification failed for %s", order.display_name)
