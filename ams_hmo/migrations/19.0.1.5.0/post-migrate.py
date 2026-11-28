"""Seed the new per-hospital push date.

Hospitals already uploaded get the date of their last posted Provider Profile, so only
edits made since then are sent. Hospitals never uploaded keep no date, so the cron
sends them and the portal creates them.
"""


def migrate(cr, version):
    cr.execute("""
        UPDATE res_partner p
           SET portal_push_date = sub.pushed
          FROM (SELECT l.partner_id, MAX(pp.write_date) AS pushed
                  FROM profile_line l
                  JOIN provider_profile pp ON pp.id = l.doc_id
                 WHERE pp.state = 'post'
                 GROUP BY l.partner_id) sub
         WHERE p.id = sub.partner_id
    """)
    # the old single "last run" marker is no longer used
    cr.execute("DELETE FROM ir_config_parameter WHERE key = 'ams_hmo.provider_push_last'")
