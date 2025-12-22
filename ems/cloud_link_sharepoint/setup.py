from odoo.addons.cloud_link.setup import install

required_packages = [
    "msal==1.30.0",
    "msal-extensions==1.2.0",
    "fs.onedrivefs==1.2.0",
]
install(required_packages)
