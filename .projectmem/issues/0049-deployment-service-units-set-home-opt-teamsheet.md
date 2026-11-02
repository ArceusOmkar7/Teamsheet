# #0049 Deployment service units set HOME=/opt/teamsheet even though the private-repository setup assigns the teamsheet service account home to /var/lib/teamsheet, allowing runtime state to mix with the application checkout.

- 2026-11-02T18:39:39Z `issue`: Deployment service units set HOME=/opt/teamsheet even though the private-repository setup assigns the teamsheet service account home to /var/lib/teamsheet, allowing runtime state to mix with the application checkout. [deploy/gcp/teamsheet-api.service]
- 2026-11-02T18:40:36Z `attempt`: Aligned both systemd units with the service account's dedicated HOME by replacing HOME=/opt/teamsheet with HOME=/var/lib/teamsheet. [deploy/gcp/teamsheet-api.service] (worked)
- 2026-11-02T18:40:47Z `fix`: Verified the corrected service definitions consistently use HOME=/var/lib/teamsheet and pass git diff --check. [deploy/gcp/teamsheet-api.service]
