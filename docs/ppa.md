# Publishing to the PPA

Theme Roller is published two ways from the same files:

- the `.deb` on GitHub's Releases page (`tools/build-deb.py`)
- a Launchpad PPA, so Mint users get it, and its updates, through apt and the
  Update Manager (`debian/`, which runs `tools/build-deb.py --stage`)

Launchpad builds the package itself from a signed source upload. These steps
are done on your own computer: your GPG key never leaves it.

## Once

1. **Tools:**

   ```bash
   sudo apt install devscripts dput debhelper gnupg
   ```

2. **A Launchpad account** at <https://launchpad.net>, with the same email
   address you'll sign packages with.

3. **A GPG key** (RSA 4096, your name and that email):

   ```bash
   gpg --full-generate-key
   ```

   Then send it to Ubuntu's key server and add it to Launchpad
   (Launchpad → your profile → OpenPGP keys; it shows the steps, including
   the confirmation email you decrypt):

   ```bash
   gpg --keyserver keyserver.ubuntu.com --send-keys YOUR-KEY-ID
   ```

4. **Sign Launchpad's Code of Conduct** (your profile page links it). PPAs
   need it.

5. **Create the PPA** (your profile → Create a new PPA). One PPA can hold all
   your apps, so give it a general name, such as `xl-apps`. Users add it once:
   `sudo add-apt-repository ppa:xl-cheese/xl-apps`.

6. **Tell the Debian tools who you are** (`dch` writes this into each new
   changelog entry, and it must match the key's email, which `debian/control`
   already has), in `~/.bashrc`:

   ```bash
   export DEBFULLNAME="Wesley Hayslip"
   export DEBEMAIL="xl_cheese@hotmail.com"
   ```

## Each release

After the release's version is in `cheeselooks/__init__.py` and merged to main:

1. **A clean copy of main:**

   ```bash
   git clone https://github.com/xlcheese/theme-roller.git && cd theme-roller
   ```

2. **The changelog entry**, for Ubuntu 24.04 "noble" (Linux Mint 22's base);
   the version must be the app's. The release pull request usually adds it
   already (check the top of `debian/changelog`). If it doesn't:

   ```bash
   dch -v 0.9.5 -D noble "Theme Roller 0.9.5: see CHANGELOG.md"
   ```

   Commit it to the repository too, so the next release starts from it.

3. **Build and sign the source package** (it asks for your key's passphrase):

   ```bash
   debuild -S -sa
   ```

4. **Upload:**

   ```bash
   dput ppa:xl-cheese/xl-apps ../theme-roller_<version>_source.changes
   ```

   Launchpad emails you when it has accepted the upload. The build takes a
   few minutes to an hour; a failed build sends an email, a successful one
   usually doesn't. The PPA's page (View package details) shows the progress.

5. **Mint 27** (Ubuntu 26.04 "resolute"), and any later release: first wait
   for the noble build. A build can sit at "Pending" in Launchpad's queue for
   hours. It's ready when the package's **Builds** says "Successfully built"
   and **Package files** lists `theme-roller_<version>_all.deb`. Then, on the
   PPA's page: "Copy packages", tick the new version, Destination series
   **Resolute**, **Copy existing binaries**. Theme Roller is the same on every
   release (Architecture: all), so nothing needs rebuilding.

   Copying too early fails with "source has no binaries to be copied" or "same
   version already building". Wait, then copy again. "Rebuild the copied
   sources" doesn't work here either: a PPA builds each version only once.

A version can only be uploaded once. A fix to a release goes out as a new
version (0.9.4.1, or 0.9.5).

## Checking first

Before an upload, the package can be built locally without signing, the same
way Launchpad will:

```bash
dpkg-buildpackage -us -uc -b
```

It writes `../theme-roller_<version>_all.deb`, which should hold the same
files as `tools/build-deb.py`'s (the tests check the two stay in step).
