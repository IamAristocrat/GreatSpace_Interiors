# GSI Hostinger manual release checklist

Do not deploy the staging branch unchanged: it intentionally contains noindex. Review the site, clear image permissions, verify contact numbers and approve all content first.

1. Download the approved GitHub branch ZIP or clone it locally. Keep a backup of current Hostinger site and DNS/email records.
2. Run `python3 prepare-hostinger.py --approved` from the repository root. This creates a clean `hostinger-release` folder and `hostinger-release.zip` with only client-facing static files. It removes staging noindex/nofollow tags, prepares production robots.txt, excludes Vercel configuration and internal documents, updates language URLs, and checks local references. Review its report. No Node.js or PHP backend is required for the current WhatsApp handoff.
3. In Hostinger hPanel choose Websites > greatspaceinteriors.com > Manage site > Advanced > Git. Connect GitHub, authorise this repo only. To use direct Git deployment, commit the CONTENTS of hostinger-release to a separate reviewed release branch (root files), select that branch, confirm target public_html for this domain, and deploy. Disable automatic deployments if manual control is preferred. Alternatively upload hostinger-release.zip to the correct site's public_html via File Manager, extract, and make index.html directly inside public_html. Backup first; do not overwrite an unrelated site.
4. Verify TLS, www-to-apex redirect, existing MX/TXT email DNS records, home/gallery/journal/knowledge centre/technical discussion, local image/video assets, mobile layout and a consented WhatsApp test. Verify robots.txt and sitemap.xml on the production domain. Only after checks, verify the domain in Search Console and submit sitemap.xml. Configure GBP and conversion measurement separately. Keep staging noindex.
5. Rollback: restore the prior backed-up site and previous DNS configuration if changed. Verify email and public website again.

Hostinger official guide: https://www.hostinger.com/support/1583302-how-to-deploy-a-git-repository-in-hostinger/
