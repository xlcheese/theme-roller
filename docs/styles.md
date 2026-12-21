# Writing a style

A **style** decides how things are drawn: the edges of buttons and fields (borders, highlights, shades, shadows), what hovering and pressing look like, the kind of tabs, menu hovers, and the Cinnamon panel's buttons. It doesn't hold colors of its own. It's written in terms of your theme's colors (`accent`, `button`, `text`…), so one style works with any colors, light or dark.

A style is one file, `style.toml`, in a folder named after it:

```
~/.local/share/theme-roller/styles/<name>/style.toml
```

The built-in styles are in [`styles/`](../styles/) in the repository: they're the best examples of what a style can do. Two smaller ones are in [`docs/examples/`](examples/): **Bevel** (a classic raised look) and **Float** (borderless controls with soft shadows).

## Start from the starter style

1. In Theme Roller, open the **Documentation** tab and click **Create a starter style…**, and give it a name. It writes a `style.toml` with every option in it: the essentials switched on, everything else switched off with a `#`, each with a short note.
2. Open the file in a text editor (Xed is fine).
3. Pick your style on the **Style** tab. The preview shows it.
4. Edit and save. Pick the style again to reload it, and watch the preview.
5. When it looks right, click **Apply**.

**Check a style sheet for issues…** on the Documentation tab reads a `style.toml` as Theme Roller does and lists anything it can't use, with what to fix. From a terminal:

```bash
theme-roller check-style ~/.local/share/theme-roller/styles/<name>
```

A style with mistakes still loads where it can: anything Theme Roller can't read falls back to the default, and the check tells you which.

## The file at a glance

```toml
name = "My Style"
author = "Your name"
description = "One line, shown in the style list."

[defaults]          # settings suggested when the style is picked
[edges.raised]      # named sets of layers: borders, highlights, shadows…
[widgets]           # which edge each widget uses at rest, on hover, pressed, focused
[panel]             # the Cinnamon panel and its main menu
[palette]           # surfaces worked out your own way
[notification]      # Cinnamon's notification popups
[title_bar]         # header bars and title bars
[title_buttons]     # the window buttons' colors
[focus_ring]        # the keyboard focus ring's color
```

Only `name` is required. Everything left out uses Theme Roller's defaults.

## Colors

Anywhere a color goes, you can write:

- **A name from the theme's palette:** `bg`, `base`, `text`, `text_dim`, `accent`, `accent_fg` (text on the accent), `accent_hover`, `accent_press`, `button`, `button_hover`, `pressed`, `header`, `sidebar`, `border`, `border_strong`, `border_hover`, `menu_bg`, `menu_hover`, `menubar_hover`, `destructive`, `scroll_slider`, `scroll_hover`, `trough`, `white`, `black`, and a few more. These follow the user's colors, so the style does too.
- **A fixed color:** `"#C0C0C0"`. It won't follow the user's colors, so use it sparingly. In `[palette]` it isn't allowed at all.
- **An expression**, built from the names and other expressions:

| Expression | What it gives |
|---|---|
| `mix(a, b, 0.3)` | `a` moved 30% of the way to `b` |
| `lighter(c, 0.2)` | `c` 20% of the way to white |
| `darker(c, 0.2)` | `c` 20% of the way to black |
| `alpha(c, 0.5)` | `c`, half see-through |
| `lift(c, 0.7)` | a hover that works on light and dark surfaces: lighter on light ones, toward the text on dark ones |
| `spin(c, 180)` | the hue turned by degrees, just as light: a second accent that follows yours (180 the opposite, 120 / 240 triadic, 30 / -30 neighbours) |
| `saturate(c, 0.5)` | more vivid: 0 to 1 of the way to the most vivid the screen shows, hue and lightness kept; negative toward grey |

They nest: `"saturate(lighter(spin(accent, 189), 0.35), 0.98)"` turns a muted teal `#498588` into a coral `#FF7969`, and follows any other accent the same way.

## `[defaults]`: suggested settings

Applied when someone picks the style (they can change them afterwards):

```toml
[defaults]
roundness = 15          # 0-100
gradient = 10           # 0-100
depth = 50              # 0-100: how strong edges and shadows are
unfocused_depth = 70    # % of the button layers and title bar gradient kept in unfocused windows
panel_opacity = 70      # 30-100
menu_opacity = 94
notification_opacity = 94
panel_roundness = 0     # left out: the panel follows Global
panel_gradient = 10
menu_roundness = 15     # left out: menus follow Global
menu_item_roundness = 15
panel_label_weight = "bold"   # "bold", "regular" or "light"
```

## Edges

An **edge** is a named set of layers that widgets use. Each has a `border` (a color, or `"none"`) and any of these layers:

| Layer | What it draws | Example |
|---|---|---|
| `highlight` | a light line along the top, inside | `{ y = 1, color = "white", alpha = 0.3 }` |
| `left`, `right`, `sides` | lines down the sides, inside | `{ x = 1, color = "white", alpha = 0.1 }` |
| `shade` | a dark line along the bottom, inside | `{ y = -1, color = "black", alpha = 0.05 }` |
| `inner` | an inner shadow, for sunken fields | `{ y = 1, blur = 2, color = "black", alpha = 0.05 }` |
| `shadow` | a drop shadow under the widget | `{ y = 2, blur = 3, color = "black", alpha = 0.06 }` |
| `recess` | the background pressed in around the widget: dark top and left, light bottom and right | `{ color = "black", alpha = 0.08, light = "white", light_alpha = 0.35 }` |
| `ring` | a ring around the widget (focus) | `{ width = 1, color = "accent", alpha = 0.5 }` |
| `outline` | a thin line just outside | `{ width = 1, color = "black", alpha = 0.1 }` |

Layer keys: `x`, `y` (offset in pixels), `blur`, `spread`, `width`, `color`, `alpha`, and:

- **`alpha_dark`**: the alpha on dark surfaces (dark themes, dark title bars), where a shadow usually needs to be stronger and a white highlight weaker.
- **`grow = true`**: the offset and blur grow with Depth too, not just the alpha.
- **For `recess`:** `light`, `light_alpha` and `light_alpha_dark` set its light bottom and right side.

**Alpha values are written for Depth 50.** The Depth slider scales them, so a style looks right across the slider's range.

**Highlights and shades adapt to the surface.** A white line looks much stronger on a coral button than on a near-white one, so Theme Roller tones it down there. `adapt_strength` (top of the file, default `0.6`) sets how much: `0` not at all, `1` fully.

The starter style defines `raised`, `raised_hover`, `sunken`, `focus` and `flat`. Name your own as you like, for example:

```toml
[edges.raised]
border    = "border_strong"
highlight = { y = 1, color = "white", alpha = 0.30 }
shadow    = { y = 2, blur = 3, color = "black", alpha = 0.06, alpha_dark = 0.30 }

[edges.accent_line]     # just a line, for outlined hovers (KDE Breeze's look)
border = "accent"
```

## Button faces

At the top of the file, `gradient_shape` sets how button faces are shaded (the Gradient slider sets how much):

| Shape | Look | Its settings |
|---|---|---|
| `"smooth"` | top to bottom | |
| `"split"` | glossy, a step at the middle (Clearlooks Gummy) | `split_step` (0-1): how much of the fade is the step |
| `"glass"` | light reflected from below | `split_step`, and `glass_return` (0-1): how far the bottom climbs back |
| `"inverted"` | lit from below: a bright top edge, a dip, a long climb back, a dark bottom edge | `inverted_edge` (0-0.5: 0.10 shallow, 0.15 deep), `inverted_glow` (0-1), `inverted_shade` (0-1) |

Also at the top:

- **`dividers`**: the lines between sections (frames, panes, toolbars, lists, separators). Left out, they're mixed toward the text. `"darker(bg, 0.35)"` draws them darker, as Mint-Y Dark does.
- **`spin_gap`**: `0` joins a spin button's field and − + buttons in one box (Mint-Y); a few pixels draw them apart.

## `[widgets]`

Each widget says which edge it uses in each state, and its colors:

```toml
[widgets]
button         = { edge = "raised", hover_edge = "raised_hover", pressed_edge = "sunken", hover_color = "button_hover" }
suggested      = { like = "button", border = "accent_press", hover_color = "accent_hover" }
toolbar_button = { edge = "flat", hover_edge = "raised", pressed_edge = "sunken", hover_color = "lift(header, 0.7)" }
entry          = { edge = "sunken", focus_edge = "focus" }
```

**The widgets:**
- **Buttons:** `button`, `suggested` (accent buttons such as Save), `destructive` (red buttons such as Delete), `linked` (joined buttons: path bars, view switchers), `combo` (drop-down lists).
- **Toolbars and title bars:** `toolbar_button`, `title_button`, `close_button`.
- **Fields and controls:** `entry` (text fields), `check` (check boxes and radio buttons), `switch`, `scrollbar` (its thumb).
- **Tabs, menus and lists:** `tab`, `menu_item` (apps' menus, and Cinnamon's right-click and applet menus), `menubar_item`, `sidebar_row` (Nemo's sidebar, file dialogs, settings-style page lists).
- **The panel:** `panel_button` (the Cinnamon panel's window list, launchers and applets).

**Their keys:**
- **`like`**: start from another widget's settings, e.g. `like = "button"`.
- **Edges by state:** `edge`, `hover_edge`, `pressed_edge`, `focus_edge`.
- **Borders:** `border`, `hover_border`.
- **Faces:** `color` (the resting face: `button`, `panel_button`, `scrollbar`), `hover_color`, `pressed_color` (`scrollbar`), `selected_color` (`tab`, `menu_item`, `panel_button`, `sidebar_row`).
- **Text:** `hover_fg` and `selected_fg` for the text on those faces. Left out, Theme Roller picks a color that reads.
- **Tabs:** `tab_kind`: `"boxed"` (joined to the page), `"open"` (Mint-Y), `"pills"` or `"claude"`. `active_marker`: `"none"`, `"line"` (an accent line) or `"glow"` (Clearlooks).
- **Panel buttons:** `selected_border` (around the focused window's button), `padding` (0-24px, left and right), `spacing` (0-12px between window-list buttons), and `active_marker`.

A `hover_edge` on `menu_item` or `sidebar_row` draws only the edge's border, as a line inside the item, so nothing moves.

**Text fields in GTK 3 apps don't get a hover.** GTK 3 never tells a theme a text field is hovered, so `entry`'s `hover_edge` only shows in GTK 4 apps.

## `[panel]`: the Cinnamon panel and main menu

```toml
[panel]
color          = "darker(bg, 0.14)"   # the panel's own color
gradient_shape = "inverted"           # "smooth" or "inverted", with the inverted_* settings
menu_bg        = "darker(bg, 0.05)"   # Cinnamon's menus: main, applet and right-click
menu_category  = "accent"             # the main menu's selected category
menu_hover     = "lift(menu_bg, 0.7)" # the main menu's hover
menu_hover_fg  = "text"
menu_fav_hover = "darker(accent, 0.2)"  # the favorites column's hover
menu_hover_edge    = "accent_line"    # a line around the hovered app or category
menu_category_edge = "accent_line"    # and around the selected category
menu_hover_shape   = "smooth"         # the main menu's hovered items: "smooth" or "inverted"
menu_see_through   = true             # hovers as see-through as the menu (Menu opacity)
```

Cinnamon draws only two colors in a gradient, so `"inverted"` on the panel is drawn as a soft glow from the top edge, the gradient turned over, and a 1px line along the bottom.

## `[palette]`: surfaces of your own

A style can work out four surfaces its own way, from the user's colors. Expressions only: a fixed `#RRGGBB` wouldn't follow the color choosers, so it's refused.

```toml
[palette]
header  = "darker(bg, 0.26)"    # menu bars, toolbars, the title bar: one dark band (Mint-Y Dark)
base    = "bg"                  # fields, lists and pages in the window color
sidebar = "darker(bg, 0.04)"
menu    = "lighter(base, 0.3)"  # apps' menus and popovers (default: base)
```

Everything worked out from them follows: selections, hovers, menus.

## `[notification]`, `[title_bar]` and `[title_buttons]`

```toml
[notification]
kind  = "line"      # "line" (an accent line on top), "flat" or "bordered"
color = "accent"

[title_bar]
color  = "darker(saturate(accent, 0.2), 0.11)"   # the title bar (xl-Classic's follows the accent)
text   = "white"           # its text; left out: white or your text, whichever reads
border = "title_bar"       # the window's edge; "title_bar" is the bar's color
bottom_line = "darker(title_bar, 0.25)"   # a line where the bar meets the menu bar or toolbar;
                           # left out: none (the bar blends into it). Good with glass
highlight      = 0.15      # the light line along the top of header bars (0 = none)
highlight_dark = 0.08      # the same on dark title bars
gradient_shape = "smooth"  # smooth, split, glass or inverted, with their settings

[title_buttons]            # for the xl-Cheeselooks, Linked and Classic button styles
color         = "button"
hover_color   = "button_hover"
pressed_color = "pressed"
border        = "border_strong"
hover_border  = "border_hover"
glyph         = "text"     # left out: picked to read on each face
close_hover   = "accent"   # every button style: "accent", "hover" (as the others) or a color
```

The style's own `gradient_shape` doesn't apply to title bars: they're smooth unless `[title_bar]` says otherwise.

`color`, `text` and `border` are what the Window Borders tab's colors follow while they're on **Follow theme**: a theme that uses the style gets a title bar that changes with its accent, and a color picked on that tab still wins. They're worked out from your colors, so a fixed `#RRGGBB` isn't allowed there. Left out, the title bar is the toolbar color, with your text and the window border.

```toml
[focus_ring]
color = "accent"           # the keyboard focus ring; left out: your text at 25%, as Mint-Y
```

The same goes for the focus ring: it's what **Details → Focus ring**'s color follows until you pick one there. Its width and dash style stay settings of the theme.

## Tips

- **Test on light and dark.** Switch the theme between a light and a dark one with your style picked. A shadow that's right on light is usually too weak on dark, which is what `alpha_dark` is for.
- **Use palette names, not fixed colors**, so the style follows any accent and background.
- **Dark styles:** outlines read better a step darker than the surface (`darker(bg, 0.42)`) than as light grey lines; give accent and delete buttons a dark rim (`border = "darker(accent, 0.4)"`).
- **Share it:** save a theme that uses your style and export it (**Import & Export**). The `.xltheme` file carries the style with it.
