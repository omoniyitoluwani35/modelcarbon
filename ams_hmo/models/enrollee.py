import re

from odoo import api, fields, models

SCHEMES = [
    ('nysc', 'NYSC'),
    ('nhia', 'NHIA'),
    ('private', 'Private'),
]

# Schemes whose employer must never reach the provider portal.
MASKED_SCHEMES = {'nhia'}

# Employer tags (res.partner category_id) that decide the scheme. Anything else is Private.
TAG_SCHEMES = {'nhia': 'nhia', 'nysc': 'nysc'}


def scheme_from_employer(employer):
    """'nhia' / 'nysc' when the employer carries that tag (case-insensitive), else 'private'."""
    tags = {(name or '').strip().lower() for name in employer.category_id.mapped('name')}
    for tag, scheme in TAG_SCHEMES.items():
        if tag in tags:
            return scheme
    return 'private'


def _portal_safe(text):
    """The portal parses the payload by swapping quotes, so quotes and
    backslashes in a value would break the whole batch."""
    return re.sub(r'["\'\\]', '', text or '').strip()


class Enrollee(models.Model):
    _inherit = 'enrollee'

    # Set from the employer's tags, never by hand: an employer tagged NHIA or NYSC
    # gives that scheme, every other employer (or none) gives Private.
    scheme = fields.Selection(
        SCHEMES, string='Scheme', index=True, store=True, readonly=True,
        compute='_compute_scheme',
        help="Set automatically from the employer's tags: NHIA or NYSC, otherwise Private.")

    @api.depends('employer', 'employer.category_id', 'employer.category_id.name')
    def _compute_scheme(self):
        for rec in self:
            rec.scheme = scheme_from_employer(rec.employer)

    def send_batch(self, url, lines):
        """Add scheme and employer to each enrollee before it goes to the portal.

        hmo_integration builds the payload from SQL in action_upload(); each line
        carries the enrollee id, so look the extra values up in one go. For NHIA
        enrollees the employer is left out entirely (item 6: masked on the portal).
        """
        ids = [int(line['id']) for line in lines if line.get('id')]
        records = self.env['enrollee'].sudo().with_context(active_test=False).browse(ids)
        extra = {
            rec.id: {
                'scheme': rec.scheme or '',
                'employer': '' if rec.scheme in MASKED_SCHEMES else _portal_safe(rec.employer.name),
            }
            for rec in records
        }
        for line in lines:
            line.update(extra.get(int(line.get('id') or 0), {'scheme': '', 'employer': ''}))
        return super().send_batch(url, lines)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def write(self, vals):
        res = super().write(vals)
        if 'category_id' in vals and self.ids:
            # The scheme of this employer's enrollees may have changed: mark them
            # as updated so the next enrollee push sends the new scheme to the portal.
            self.env.cr.execute(
                "UPDATE enrollee SET write_date = now() AT TIME ZONE 'UTC' WHERE employer IN %s",
                (tuple(self.ids),))
        return res


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    enrollee_scheme = fields.Selection(related='enrollee_id.scheme', string='Scheme')
