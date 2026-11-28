# Copyright 2019 The Nacmara Company
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "HMO Integration",
    "summary": "HMO Integration System",
    "version": "1.0",
    "category": "Purchases",
    "website": "",
    "author": "The Nacmara Company",
    "license": "AGPL-3",
    "depends": ["base","hmo_management"],
    'sequence': -1,
    "data": [
        "views/profile_view.xml",
        "security/ir.model.access.csv",
    ],
    'installable'   : True,                  
    'application'   : True,
    'auto_install'  : False
}
