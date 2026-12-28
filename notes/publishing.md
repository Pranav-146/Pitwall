# Publishing the dashboard on Streamlit Community Cloud

**Live since 2026-12-28:** https://pitwall-replay.streamlit.app

Steps from the [Streamlit docs](https://docs.streamlit.io/deploy/streamlit-community-cloud), read on 2026-12-28. Button names may
have changed since. Pranav does the sign-in and the publishing.

## Before you start

- [ ] The commits you want live are on `main` on GitHub. The site runs what's on GitHub, not what's on your computer.
- [ ] GitHub shows exactly seven files in `app/data/`, plus `app/requirements.txt` and `.streamlit/config.toml`.

## Publish

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with the GitHub account that owns the repo. Read what access it
   asks for before you accept.
2. Choose **Create app**, then the option for an app that's already on GitHub.
3. Fill in:

   | Field | Value |
   |---|---|
   | Repository | `Pranav-146/Pitwall` |
   | Branch | `main` |
   | Main file path | `app/streamlit_app.py` |
   | App URL | `pitwall-replay` |

4. Open **Advanced settings**:
   - **Python version: 3.12.** Check it now: changing it later means deleting the app and deploying again.
   - **Secrets: leave empty.** The app needs none.
5. Choose **Deploy** and watch the log.

The log should install from `app/requirements.txt` (`streamlit==1.69.0`). Streamlit uses the requirements file next to the main file
before the one in the repo root, which belongs to the simulator. If the log shows `lightgbm` or `fastf1`, it picked the wrong
file: stop and check the main file path.

## Check after it goes live

Use a private browser window, so you see what a visitor sees. All of these were done on the live site on 2026-12-28:
the last two by Pranav, the others by Pranav's reviewer.

- [x] It opens without signing in.
- [x] It opens on the Chinese GP 2025, 50% cut: "15 of 16 drivers landed inside their 80% range. Missed: TSU (16, range 8 to 15)".
- [x] Both notes are above the chart: "Not confirmed on 2025" and "Hindsight mode".
- [x] `https://pitwall-replay.streamlit.app/?race=202301&cut=25` opens the Bahrain GP 2023 at the 25% cut.
- [x] `https://pitwall-replay.streamlit.app/?race=zzz&cut=9` opens the Chinese GP 2025 with no error.
- [x] **Was it a good lap to stop?** says 41 of 1,117 stops can be answered, and opens on NOR, Bahrain GP 2023, lap 37.
- [x] **The 2025 results** says INCONCLUSIVE, with 86.8% (401 of 462) against the 86% limit.
- [x] **Method and limits** opens, with the credits and licences.
- [x] It's readable on your phone, and in light and dark mode.
- [x] The log has no errors.

The link is in the README in three places: the screenshot, the line below it, and "Aim and status".

## Good to know

- **It goes to sleep** after 12 hours without visitors. Anyone can wake it with the button on the page. Open it yourself shortly
  before you show it to someone.
- **A push to `main` updates the live app**, so treat every push as publishing.
- **After a push that changes `app/charts.py` or another shared file, the app may need a reboot.** On 2026-12-28 the live site kept an
  old copy of `charts.py` until it was rebooted. Use **Manage app > Reboot app**, then check the pages.
- **The live site runs Python 3.14.11, not the 3.12 recommended above.** The log of the 2026-12-28 reboot shows it. All four pages were
  opened and work, and the packages match `app/requirements.txt`, so it stays as it is. The automatic tests run on 3.12, not 3.14.
  Changing the version would mean deleting the app and deploying it again.
- **If it's stuck:** open **Manage app** at the bottom right, read the log, then choose **Reboot app**.

## Take it down

- **Delete it:** at share.streamlit.io, open the menu (⋮) beside the app, choose **Delete** and type the confirmation it asks for.
  The link stops working. The code and data stay on GitHub.
- **Hide it for now:** app **Settings > Sharing**, then "Only specific people can view this app". A free account can have one
  private app at a time.
- **Remove Streamlit's access to GitHub (optional):** on GitHub, look under **Settings > Applications**. The Streamlit pages I read
  don't cover this step.
- Remove the link from the README afterwards.

Deleting the app doesn't remove the seven data files from GitHub. They're in the public repo and its history.
