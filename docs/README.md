# Theme Roller documentation

Theme Roller makes a complete theme for your Linux Mint Cinnamon desktop from a few colors and settings: apps (GTK 3, GTK 4 and libadwaita), the Cinnamon panel and menus, window borders, and the apps that don't follow Mint's theme on their own.

## Getting started

- **[Installing](../README.md#installing)**: from the PPA (updates come through the Update Manager) or the `.deb` on the Releases page.
- **[A tour of the tabs](../README.md#a-tour-of-the-tabs)**: what each tab of the app does.
- **[How far Theme Roller reaches](../README.md#how-far-theme-roller-reaches)**: which apps follow your theme, and which need a switch on the Integration tab.
- **[Uninstalling](../README.md#uninstalling)**: take Theme Roller off your desktop first, then uninstall. If you already uninstalled, there's a one-line command and a list of what to tidy.

The app's own **Documentation** tab has a short note on each tab.

## Themes and styles

A **theme** is your colors and settings: everything on the app's tabs. A **style** is how things are drawn: edges, shadows, hovers, tabs and the panel's buttons. Any theme can use any style.

- Pick a theme on the **Theme** tab. Change anything and it becomes **Custom**; **Save Theme…** keeps it under a name.
- Share a theme with **Import & Export**: it makes one `.xltheme` file with every setting, and the style too if the theme uses one of your own.
- Make your own style: **[the style sheet guide](styles.md)**.

## The command line

Everything the app does can also be done from a terminal: `theme-roller apply`, `theme-roller revert`, `theme-roller remove`, `theme-roller check-style`, and more. The [command list](../README.md#the-command-line) is in the README, and `theme-roller --help` shows them all.

## When something doesn't look right

- **An app didn't change after Apply.** GTK 3 apps (Nemo, Xed, most of Mint's own apps) change right away. GTK 4 and libadwaita apps, Qt apps (VLC) and Velocitty read their colors when they start: close and reopen them.
- **Qt apps (VLC) don't follow the theme.** Check Integration → Qt apps. The first time, they need one new login (it sets `QT_QPA_PLATFORMTHEME` in `~/.profile`). Regular Qt apps also need qt5ct: `sudo apt install qt5ct`.
- **Flatpak apps don't follow the theme.** Flatpak apps can't see your theme unless you let them: Integration → Flatpak apps.
- **Window borders didn't change.** On X11, Apply restarts Cinnamon by itself when they change (your windows stay open). On Wayland, Cinnamon can't restart: most title bars change right away, the rest at your next login.
- **Velocitty (Mint 27's terminal) shows the wrong header bar colors.** Theme Roller matches Velocitty's window to the palette Velocitty uses when you click Apply. After choosing another palette in Velocitty, click Apply again, then close and reopen Velocitty.
- **The menu shows a gear icon for Theme Roller after an update.** Cinnamon kept the icon it found while the update was being installed. Restart Cinnamon (Ctrl+Alt+Esc) or log out and in.
- **You picked another theme in Mint's Themes settings.** Theme Roller's theme watcher notices and takes its colors out of your other apps. **Revert** in Theme Roller goes back to the theme you had before your last Apply.
- **Something else.** Please [open an issue](https://github.com/xlcheese/theme-roller/issues) with a screenshot, your Mint version, and the theme and style you use.

## For developers

How Theme Roller works and why, release steps and ideas in progress are in [docs/dev](dev/):

- [design-spec.md](dev/design-spec.md): the design, decisions and roadmap
- [ppa.md](dev/ppa.md): publishing a release to the Launchpad PPA
- [cinnamon-four-stop-gradient.md](dev/cinnamon-four-stop-gradient.md): a proposed Cinnamon change
- [pitch.md](dev/pitch.md): early notes on presenting the project
