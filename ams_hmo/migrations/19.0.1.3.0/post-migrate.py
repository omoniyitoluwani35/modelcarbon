"""Scheme now comes from the employer's tags: recompute it for every enrollee
and mark the ones that changed so the next push sends them to the portal."""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    cr.execute("SELECT id, scheme FROM enrollee")
    before = dict(cr.fetchall())
    enrollees = env['enrollee'].with_context(active_test=False).search([])
    env.add_to_compute(enrollees._fields['scheme'], enrollees)
    enrollees.flush_recordset(['scheme'])
    cr.execute("SELECT id, scheme FROM enrollee")
    changed = [eid for eid, scheme in cr.fetchall() if before.get(eid) != scheme]
    if changed:
        cr.execute("UPDATE enrollee SET write_date = now() AT TIME ZONE 'UTC' WHERE id IN %s", (tuple(changed),))
