# Cloudlink v1.2.3

- Fix preset_selection: make sure DomainSelector.domain is a string
- Fix file chooser: make props optional
- Fix unbound object

### Google Drive v1.0.3

- Fix 'cl_link.drive.gdrive' object has no attribute 'service_account_info'

# Cloudlink v1.2.2

- Fix sync of attachment drives

### Sharepoint v1.0.2

- Fix OAuth 2.0 scopes
- Use temporary directory for lock location

### Database v1.0.0

- initial release

# Cloudlink v1.2.1

- Allow "-()[]" in drive names
- Redirect to root of File Explorer, if an invalid path is accessed
- Improve error messages of Sync Jobs
- Fix relation between `cl_link.drive` and `cl_link.drive.<type>`
- Fix access rights

### Google Drive v1.0.2

- Fix relation between `cl_link.drive` and `cl_link.drive.gdrive`
- Fix access rights

### SharePoint v1.0.1

- Fix: Hide Authorize button in other drive types
- Fix relation between `cl_link.drive` and `cl_link.drive.sharepoint`
- Fix access rights

### SFTP v1.0.0

- initial release

### URL Attachment v1.0.1

- Minor fixes

# Cloudlink v1.2.0

- Add path of file explorer to URL
- Add file size of static files
- Update vuefinder-wsgi to 1.3.1

**File Explorer**

- Archive files (Create .zip file)
- Extract .zip files
- Download multiple files/folders as an archive

# Cloudlink v1.1.0

- Add config option cloudlink.local_root
- Add Drive.docs_url
- AttachmentFS: support static files
- Fix Sync.running
- Minor fixes and improvements
- Add live_test_url
- Bump version of vuefinder-wsgi

### Google Drive v1.0.1

- Add live_test_url
- Minor fixes

### SharePoint v1.0.0

- initial release

# Cloudlink v1.0.0

- initial release

### Google Drive v1.0.0

- initial release

### URL Attachment v1.0.0

- initial release
