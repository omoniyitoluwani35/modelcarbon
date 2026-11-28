{
    "name": "AMS HMO Extensions",
    "summary": "Zones and zone emails, enrollee utilization, authorization emails and chatter "
               "sync with the provider portal, enrollee scheme, NHIS/Private profile linking, "
               "and hourly push of hospital edits to the provider portal",
    "description": """
All AMS customisations for the HMO server in one module. It replaces:
hmo_zone, hmo_utilization, hmo_claim_comm and hmo_enrollee_scheme
(their data is taken over on install).
""",
    "version": "19.0.1.8.1",
    "category": "Purchases",
    "author": "info@modelcarbon.com",
    "license": "LGPL-3",
    "depends": ["mail", "purchase", "hmo_management", "hmo_integration"],
    "data": [
        "security/ir.model.access.csv",
        "data/mail_templates_zone.xml",
        "data/mail_templates_decision.xml",
        "data/provider_push_cron.xml",
        "views/hmo_zone_views.xml",
        "views/res_partner_views.xml",
        "views/enrollee_scheme_views.xml",
        "views/claim_utilization_views.xml",
        "views/claim_decision_views.xml",
        "views/profile_views.xml",
        "views/claim_notes_views.xml",
        "views/res_partner_push_views.xml",
    ],
    "pre_init_hook": "pre_init_hook",
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
}
