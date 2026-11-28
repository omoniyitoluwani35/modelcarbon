import logging

from odoo import _, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    # Written by HMO staff and sent to the provider portal with the decision,
    # where they show read-only in the matching tab.
    diagnosis_note = fields.Text(string='Diagnosis Notes')
    product_note = fields.Text(string='Product Notes')

    def _auth_decision_payload(self):
        self.ensure_one()
        return {
            'request_name': self.api_ref,
            'partner_id': self.partner_id.id,
            'name': self.name,
            'state': self.state,
            'notes': str(self.note or ''),
            'diagnosis_notes': self.diagnosis_note or '',
            'product_notes': self.product_note or '',
        }

    def action_upload_auth(self, cnt=2):
        """Send the decision to the provider portal (same as hmo_integration),
        now with the diagnosis and product notes."""
        lines = [claim._auth_decision_payload() for claim in self]
        url = 'api/post_claims' if cnt >= 2 else 'api/post_one_claim'
        response = self.env['api.poster'].post_json(url, lines, cnt)
        if "success" not in str(response):
            raise UserError(_('An error occurred: %s') % response)
        for claim in self:
            claim.api_last_update = claim.write_date
