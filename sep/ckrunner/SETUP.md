# Part B: Gradle test JVMs as a separate user (run these yourself; each sudo needs your password)

> **Outdated in part (2026-12-06).** Step 2 copies the toolchain into a real `/media/temp_storage/cktools` folder; the current layout is a symlink to the root-owned `/opt/cktools`. Run chained `&&` commands one at a time. For the current disk and Gradle-home steps see `~/SESSION_HANDOFF_AGENT_BUILDING.md` section 7.

Goal: the test code Gradle runs cannot read ~/CipherKey1, ~/toolchain/sep, the agent workspaces, or the hook files.

1. Create the user and the shared group:
   sudo useradd --system --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin ckrunner
   sudo groupadd ckbuild
   sudo usermod -aG ckbuild ckrunner
   sudo usermod -aG ckbuild vboxuser        # log out and back in afterwards so the group applies

2. Copy the toolchain to the build disk (about 1 GB; the root disk does not have room):
   sudo mkdir -p /media/temp_storage/cktools
   sudo cp -a ~/toolchain/jdk ~/toolchain/gradle ~/toolchain/android /media/temp_storage/cktools/
   sudo chgrp -R ckbuild /media/temp_storage/cktools && sudo chmod -R g+rX /media/temp_storage/cktools

3. Let ckrunner write the build area and the Gradle home (scratch trees and the Gradle cache), keeping the group set on new files:
   (The runner's Gradle home is strongbox-build/gradle-home. Do NOT share a Gradle home with the owner: the owner's own
   runs use /media/temp_storage/gradle-home-owner, mode 700, created by vboxuser.)
   sudo chgrp -R ckbuild /media/temp_storage/strongbox-build
   sudo chown vboxuser:ckbuild /media/temp_storage/strongbox-build && sudo chmod 3775 /media/temp_storage/strongbox-build
   # sticky bit + owner vboxuser: ckrunner can create entries but cannot delete or rename the root-owned init script or anything it does not own
   chmod 755 /media/temp_storage     # NOT group-writable: otherwise ckrunner could swap gradle-home-owner / owner-build for its own
   sudo chmod -R g+rwX /media/temp_storage/strongbox-build
   sudo find /media/temp_storage/strongbox-build -type d -exec chmod g+s {} +

4. Install the wrapper, owned by root so nothing running as vboxuser can change it:
   sudo install -o root -g root -m 755 ~/toolchain/sep/ckrunner/ck-run-gradle /usr/local/bin/ck-run-gradle

5. Allow vboxuser to run that one wrapper as ckrunner, with no password:
   echo 'vboxuser ALL=(ckrunner) NOPASSWD: /usr/local/bin/ck-run-gradle' | sudo tee /etc/sudoers.d/ck-run-gradle >/dev/null
   sudo chmod 440 /etc/sudoers.d/ck-run-gradle && sudo visudo -c

6. Check the separation (these should all fail as ckrunner):
   sudo -u ckrunner ls /home/vboxuser/CipherKey1          # expect: Permission denied
   sudo -u ckrunner cat /home/vboxuser/toolchain/sep/role_hook.py   # expect: Permission denied
   sudo -u ckrunner ls /media/temp_storage/cktools/jdk/bin >/dev/null && echo "toolchain readable: OK"

Then tell me it's done and I'll switch the build scripts to run through the wrapper and verify with a real run.
