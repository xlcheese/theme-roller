# Changelog

## 0.9.4: A more vivid icon, a tidier uninstall, and a PPA

Theme Roller is on a Launchpad PPA, so updates come through the Update Manager. It has a more vivid icon, it leaves less behind when you uninstall it, and two GTK 3 fixes: drop-down lists and Nemo's path bar.

- **Nemo's path bar keeps its right end:** when the whole path fits, Nemo shows its ▶ arrow greyed out at the end of the row. It was drawn flat, so the last folder button seemed to lose its right border. It now keeps its button, greyed out, as in Mint-Y.
- **Uninstalling leaves less behind:**
  - **Remove from my desktop…** can now also delete your settings and your own themes and styles (**Also delete my settings, along with any themes and styles created with Theme Roller**, or `theme-roller remove --all`), leaving no trace in your home folder. Theme Roller then closes.
  - Uninstalled without that step, Qt apps go back to normal at the next login: Theme Roller's lines in `~/.profile` only apply while it's installed. The next Apply updates them.
  - The colors Theme Roller adds for GTK 4 apps now say in the file how to take them out.
  - The README has a new section for anyone who already uninstalled: a one-line command that runs Theme Roller's remove without installing it again, and a list of what's left to tidy by hand.
- **A more vivid icon:** a new painting of the swirl by Wesley Hayslip. The comet in Mint's Themes settings is just as vivid now, in each theme's colours.
- **Drop-down lists in GTK 3 apps open even while the mouse is moving.** GTK 3's drop-down menu closed again at once if the mouse moved as you clicked, so you had to hold it still first. They now open as a list below the button.
- **Theme Roller on a PPA:** `sudo add-apt-repository ppa:xl-cheese/xl-apps`, then `sudo apt install theme-roller`, and updates arrive through the Update Manager.

## 0.9.3: Lit from below, a second accent, and three new themes

A new inverted gradient for buttons, title bars, the panel and its menu; spin() and saturate() for colours that follow your accent; three new themes; and Theme Roller reopens where you left off.

- **A theme suggests its folder style** until you pick one yourself: choose xl-Sa and the Icons tab is waiting with Yaru folders in its colours; xl-Bottoms Up suggests Breeze. Flip the switch to use them, or pick any style, which then stays yours when you change themes. If you already have folder icons on, nothing changes.
- **Three new built-in themes:** **xl-Bottoms Up** and **xl-Bottoms Up Dark** by Wesley Hayslip, after xl-Cakewalk Dark in the list: faces lit from below (the new inverted gradient) on buttons, the title bar, the panel and the main menu. **xl-Sa Cozy**, after xl-Sa: xl-Sa on a warm background, with a coral worked out from the accent for the menu's hovers and selected category.
- **xl-Sa and xl-Sa Cozy's panels follow Global:** change the colours on the Global tab and the panel and its menus change with them (they had their own panel colours saved).
- **xl-Sa** now has a teal panel accent, and its main menu's hovers and selected category are a coral worked out from it (`saturate(spin(accent, 193), 1)`); a less rounded panel.
- **Minted and Minted Dark** get their own panel buttons with a line under the focused window, the main menu's hovers and selected category in Mint-Y's greys, a square panel, and Minted Dark a darker panel and button faces closer to Mint-Y Dark.
- **Text on colours a style works out reads like text on the accent:** a vivid face (from `spin()`, `saturate()`, a hover color) takes light text whenever it still reads, as accents do, so a coral worked out from your accent gets white text, not dark. Greys and pale faces keep whichever text reads best. Red and accent buttons keep their light text on hover too.
- **`spin()` in style sheets: a second accent that follows yours.** `spin(accent, 180)` turns the accent's hue by degrees (180 the opposite colour, 120 / 240 triadic, 30 / -30 neighbours) and keeps how light it looks, so text that reads on one reads on the other. It works in any color expression, for example `menu_category = "spin(accent, 180)"` or `mix(menu_bg, spin(accent, 30), 0.2)`. With it, **`saturate(color, amount)`** makes a colour more vivid (0-1 of the way to the most vivid a screen shows, hue and lightness kept) or greyer (negative): `saturate(lighter(spin(accent, 189), 0.35), 0.98)` turns a muted teal #498588 into a coral #FF7969.
- **Style sheets can set menu backgrounds:** `[panel]` `menu_bg` for Cinnamon's menus (the main menu, applet and right-click menus; the favorites column, sidebar and hovers keep their steps from it), and `[palette]` `menu` for apps' own menus and popovers (File, Edit, View, right-click).
- **A new gradient shape for style sheets, `inverted`** (lit from below): a bright line along the top edge, a dip, a long climb back and a dark line along the bottom edge. Like glass, it has its own settings: `inverted_edge` (how far each edge reaches in: 0.10 shallow, 0.15 deep), `inverted_glow` and `inverted_shade` (how bright and how dark the edges are). It works for buttons and window buttons, and for the title bar's own gradient (`[title_bar]`). On the title bar it has no dark bottom edge, so header bars still blend into toolbars and menu bars. The Cinnamon panel bar takes it too (`[panel]` `gradient_shape = "inverted"`): Cinnamon draws only two colours, so there it's a soft glow from the top edge, the gradient turned over and a 1px line along the bottom. The panel's buttons (window lists, applets) are drawn the same way. So can the main menu's hovered items, with `menu_hover_shape = "inverted"`. On the title bar and on tabs, the top glow fades into the dip, which climbs all the way to the colour underneath (the toolbar, the tab's page), with no dark bottom edge.
- **Scrollbar width says when Cinnamon overrides it:** Cinnamon's Themes settings can force a scrollbar width on every app ("Override the current theme's scrollbar width"), which beats any theme. The Details tab now says so under Scrollbar width, naming the switch as your Cinnamon shows it.
- **The Import & Export tab says which files it takes:** only themes made with Theme Roller (.xltheme). Themes installed in ~/.themes or /usr/share/themes are finished style sheets it can't read (a question from the French forum).
- **Theme Roller reopens where you left off:** close it with changes you haven't applied, and it opens on Custom with those changes, ready to Apply. The status line says so. Your desktop keeps what you last applied.

## 0.9.2: Boing!, see-through Velocitty and a calmer panel

A new window button style with its own glyphs, a see-through terminal for Velocitty, and pinned apps that stay flat in Mint's default panel list.

- **Boing!**, a new window button style: nothing drawn at rest or on hover; the glyph grows a little when you point at it, and settles a touch smaller as you click. The size and click area are xl-Cheeselooks Flat's.
- **This way, please**, a sixth set of window button glyphs (Boing!'s own): big, thin and crisp, arrows out to the corners to maximize and in from them to restore, a bar to minimize and an ✕ to close. Chosen by Wesley Hayslip.
- **Grouped Window List** (Mint's default panel list): a pinned app with no window open is flat; it becomes a raised button once it's running, as in Mint-X. The classic Window List keeps all its buttons.
- **Velocitty opacity** on the Terminal tab, shown when Velocitty is installed: see the desktop through its terminal, from 50% to fully opaque. Velocitty has no setting of its own for it. Reopen Velocitty after Apply.
- **The Window Borders tab says what happens on Wayland:** Cinnamon can't restart there, so most title bars change right away and the rest at your next login.
- **Dutch reads more naturally**, thanks to Olivier Baum's review of 14 lines (Save Theme… is now Thema opslaan…).

## 0.9.1: Wayland, Velocitty and new themes

Ready for the Linux Mint 27 beta: Wayland sessions, and Mint's new terminal, Velocitty. Five new built-in themes, and more for style sheets to set.

- **The theme is called Theme-Roller** in Mint's Themes settings (Applications, Desktop and Icons), not xl-Cheeselooks, so it says which tool to open to change it. Its folders are `~/.themes/Theme-Roller` and `~/.icons/Theme-Roller`. If you used 0.9.0, your next **Apply** moves everything over by itself and removes the old folders; **Revert** still goes back to what you had. The built-in themes and styles keep their xl- names.
- **More things answer the pointer** in every theme: text fields' borders darken on hover in GNOME-style (GTK 4) apps (more with Hover strength, or a border of your own with `entry` `hover_edge`; GTK 3 apps don't tell themes a text field is hovered), a checked checkbox or radio button lightens like a button does, and switches lighten on and off.
- **Style sheets can outline hovers and selections**, as KDE's Breeze does:
  - `menu_item` `hover_edge`: a line around the hovered item in apps' menus and in Cinnamon's right-click, applet and panel launcher menus;
  - `sidebar_row` (new): `hover_color`, `selected_color`, `hover_edge` and `selected_border` for Nemo's sidebar, file dialogs and settings-style page lists;
  - `[panel]` `menu_hover_edge` and `menu_category_edge` for the Cinnamon main menu, and `menu_see_through = true` to let the desktop show through its hovers as it does through the menu.

  The lines are drawn inside the item, so nothing shifts. The starter style sheet has examples.
- **xl-Cakewalk and xl-Cakewalk Dark**, new built-in themes by Wesley Hayslip, styled after KDE's Breeze: the first themes with outlined hovers and selections.
- **Minted and Minted Dark**, after Mint-Y, Linux Mint's own theme: flat and plain, matched against Mint-Y built from Mint's source, with Theme Roller's fixes. In Mint's default Aqua.
- **xl-Sa**, a new built-in theme by Ilse Hayslip, after Minted Dark in the list: muted buttons with a thin border, fields set into the window, boxed tabs, a teal accent with coral folders and panel, and Yaru folders.
- **Style sheets can set the main surfaces** in `[palette]`: `base` (fields, lists, pages), `header` (menu bars, toolbars, title bar) and `sidebar`, as expressions of your colors, so they still follow the color choosers. Minted Dark uses it to match Mint-Y Dark.
- **The status line is easier to notice:** an icon for the kind of message, a soft glow when a new one appears, errors tinted in the theme's red and things that need your attention in its accent. Still one line, so the window doesn't grow.
- **Velocitty** (Linux Mint 27's new terminal) follows your theme: Theme Roller gives it a "Theme Roller" palette with your terminal colors and your title bar color, keeping Mint's red and blue warnings for root and remote sessions. It switches Velocitty to it the first time; pick another palette in Velocitty and that's kept. Taking Theme Roller's colors out, or setting GNOME-style apps to Off on the Integration tab, puts your previous palette back. With GNOME-style apps on Full (Integration tab), its window also takes your style: the title bar gradient over Velocitty's own colors (its red for root and blue for remote sessions stay), your window buttons and rounded corners, and a tab strip apart from the header bar, so the header bar is easy to grab. When the header bar takes a session color, its buttons let that color show through. The close button keeps its own hover color there too.
- **Gargantuan** window buttons reach the top of GTK 4 and libadwaita title bars: libadwaita's padding above them left a strip of title bar showing.
- **Updating replaces an old theme watcher:** a watcher left running from an older Theme Roller didn't know the name Theme-Roller and took your colors out of GNOME-style apps, Qt apps and text editors right after each Apply. Apply now notices a watcher from another version and starts its own.
- **Wayland sessions** (the Linux Mint 27 beta's default): Cinnamon can't restart itself there, so Theme Roller no longer tries. Most title bars change right away; older apps running through Xwayland keep their title bars until your next login, and their window button symbols meanwhile. After Apply, Theme Roller names the ones open (with xlsclients, from x11-utils); when none are, it says nothing. Apps without their own header bar get a title bar drawn by GTK there; it now follows Title bar height and your window button style, with the symbols centred.
- **xl-Big Baddy and xl-Rad folders at small sizes** (16 to 24 pixels, as in Nemo's sidebar and list view) are drawn flat from the front, so they read clearly that small.
- **Greyed-out header bar and toolbar buttons stay flat**, instead of showing a button face that can't be clicked.
- **Nemo's sidebar:** the selected row's line runs along its top and bottom only, and its text follows the sidebar selection's text color.
- **The preview no longer shows the desktop's own theme** through Theme Roller's window.
- **A tooltip color of your own** on a dark theme keeps its text readable.
- **Spanish reads naturally now**, thanks to axrusar on the Linux Mint forums, who reworded about half of it.
- **Qt apps' color scheme is called Theme-Roller** too (qt5ct lists it). The next Apply replaces 0.9.0's xl-Cheeselooks scheme and its lines in `~/.profile`.

## 0.9.0: the first release

Good ol' fashioned Linux desktop theming for your Linux Mint Cinnamon desktop.

This is Theme Roller's first public release. It's numbered 0.9 rather than 1.0 on purpose: it's been tested on real Mint desktops, but it hasn't met many of them yet. If something looks wrong on yours, please [open an issue](https://github.com/xlcheese/theme-roller/issues) with a screenshot.

### What it does

Choose three colors, turn some knobs and dials, and click **Apply**. Theme Roller builds a complete theme for your whole desktop and switches to it within a second:

- **Every kind of app:** GTK 3 and GTK 4 apps, libadwaita apps, the Cinnamon panel and menus, and the window borders.
- **A live preview.** Nothing changes on your desktop until you click Apply, and **Revert** puts your previous theme back, including Mint's own.
- **Styles** that decide how everything is drawn: edges, highlights, shadows, tabs, buttons. Make your own from a starter style sheet in which every option is explained.
- **Panel & Menu, Window Borders, Terminal, Details:** fine-tune any part separately, or leave it to follow your colors. Window Borders includes ten window-button styles, with four sets of minimize, maximize and close symbols or your icon theme's own.
- **Folder icons in your colors**, in six styles, from Mint-Y, Yaru and Breeze to two 80s school binders. Only the folders change; your icon theme stays.
- **Colors from a picture:** take your accent from your wallpaper or any image.
- **Your colors in apps that don't read the theme on their own:** GNOME-style apps, Flatpak apps, Qt apps like VLC, and text editors. **Scan my apps** shows which of your apps are which kind, and whether the theme reaches them.
- **Share themes** as a single `.xltheme` file.

### Built-in themes

xl-Cheeselooks, xl-Classic, xl-Gummy and Claude, each in light and dark, plus xl-Pigeon. Two more are waiting at the bottom of the list for anyone who scrolls that far.

### Languages

English, Spanish, German, French, Brazilian Portuguese, Italian, Russian and Dutch, following the language set in Mint. The translations are new; if you're a native speaker and something reads oddly, corrections are very welcome ([how to help](po/README.md)).

### Installing

Download `theme-roller_0.9.0_all.deb` below, double-click it, and open **Theme Roller** from the menu under Preferences. Or from a terminal:

```bash
sudo apt install ./theme-roller_0.9.0_all.deb
```

Requires Linux Mint 22 with Cinnamon. For Qt apps to get your colors, also install qt5ct (the package recommends it).

### Uninstalling

First click **About → Remove from my desktop…** in Theme Roller: Mint's default theme comes back and Theme Roller's colors leave your apps. Then uninstall it from the Software Manager, or with `sudo apt remove theme-roller`. Your settings and saved themes stay in your home folder in case you come back.

### Good to know

- **Window border changes restart Cinnamon** by themselves when you click Apply. Your windows stay open; the screen flickers once. Cinnamon only reloads window borders that way.
- **Qt apps:** the first time Theme Roller colors them, log out and back in. After that, reopening an app is enough.
- **Web-based apps** (Electron and Chrome apps) draw their own look, and no theme reaches them.
- **Built for Linux Mint 22 with Cinnamon.** Cinnamon on other Linux distributions may work, but hasn't been tested yet.

### Thanks

To everyone who remembers when theming Linux was half the fun. Developed with the help of Claude, an AI assistant by Anthropic.
