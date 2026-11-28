from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

LINK_SYNC = 'ams_other_profile_sync'   # context key: reciprocal write in progress


class ResPartner(models.Model):
    _inherit = 'res.partner'

    zone_id = fields.Many2one('hmo.zone', string='Zone', index=True, tracking=True)

    # NHIS <-> Private profile link (AMS update, section 2.1).
    other_profile_id = fields.Many2one(
        'res.partner', string='Other Profile', index=True, copy=False,
        domain="[('hcp', '=', True), ('id', '!=', id), ('nhis', '!=', nhis), ('other_profile_id', '=', False)]",
        help='The same hospital\'s profile of the other type: the Private profile of an NHIS '
             'profile, or the NHIS profile of a Private one. Both profiles point at each other.')

    @api.constrains('other_profile_id', 'nhis')
    def _check_other_profile(self):
        for partner in self:
            other = partner.other_profile_id
            if not other:
                continue
            if other == partner:
                raise ValidationError(_("A profile cannot be linked to itself."))
            if not other.hcp:
                raise ValidationError(_("%s is not an HCP, so it cannot be linked as the other profile.") % other.name)
            if bool(other.nhis) == bool(partner.nhis):
                raise ValidationError(_("%(a)s and %(b)s are both %(type)s profiles. Link an NHIS profile to a "
                                        "Private profile.", a=partner.name, b=other.name,
                                        type=_('NHIS') if partner.nhis else _('Private')))
            if other.other_profile_id and other.other_profile_id != partner:
                raise ValidationError(_("%(b)s is already linked to %(c)s.", b=other.name,
                                        c=other.other_profile_id.name))

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)
        if not self.env.context.get(LINK_SYNC):
            for partner in partners.filtered('other_profile_id'):
                partner._sync_other_profile(self.env['res.partner'])
        return partners

    def write(self, vals):
        if 'nhis' in vals and not self.env.context.get(LINK_SYNC):
            for partner in self:
                if partner.other_profile_id and bool(vals['nhis']) != bool(partner.nhis) \
                        and vals.get('other_profile_id', partner.other_profile_id.id):
                    raise ValidationError(_(
                        "%(a)s is linked to %(b)s. Remove the Other Profile link before changing Is NHIS.",
                        a=partner.name, b=partner.other_profile_id.name))
        if 'other_profile_id' not in vals or self.env.context.get(LINK_SYNC):
            return super().write(vals)
        previous = {partner.id: partner.other_profile_id for partner in self}
        res = super().write(vals)
        for partner in self:
            partner._sync_other_profile(previous[partner.id])
        return res

    def _sync_other_profile(self, previous):
        """Keep the link reciprocal: the selected profile points back at this one,
        and a profile that was unlinked stops pointing at it."""
        self.ensure_one()
        quiet = self.with_context(**{LINK_SYNC: True}).sudo()
        if previous and previous != self.other_profile_id and previous.other_profile_id == self:
            previous.with_context(**{LINK_SYNC: True}).sudo().write({'other_profile_id': False})
        if self.other_profile_id and self.other_profile_id.other_profile_id != self:
            self.other_profile_id.with_context(**{LINK_SYNC: True}).sudo().write({'other_profile_id': quiet.id})
