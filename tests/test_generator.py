"""Tests for the generator core. Run with: python3 -m unittest discover tests"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from cheeselooks import cli, desktop, matepanel, paths, velocitty, spin, editor, flatpak, icons, qt, reload, watch, gtk4, install, tabs, themes, palette, render, settings, shape, styles, tokens, titlebuttons, xfwm

REPO = Path(__file__).resolve().parents[1]
DEFAULT_STYLE = REPO / "styles" / "xl-Cheeselooks"
FLOAT_STYLE = REPO / "docs" / "examples" / "float"


def defaults() -> dict:
    return copy.deepcopy(settings.DEFAULTS)


class PaletteTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(palette.normalize("fa8562"), "#FA8562")
        self.assertEqual(palette.normalize("#abc"), "#AABBCC")
        with self.assertRaises(ValueError):
            palette.normalize("#12345")

    def test_mix_endpoints(self):
        self.assertEqual(palette.mix("#000000", "#FFFFFF", 0), "#000000")
        self.assertEqual(palette.mix("#000000", "#FFFFFF", 1), "#FFFFFF")
        self.assertEqual(palette.mix("#000000", "#FFFFFF", 0.5), "#808080")

    def test_contrast(self):
        self.assertAlmostEqual(palette.contrast("#000000", "#FFFFFF"), 21.0, places=1)
        self.assertAlmostEqual(palette.contrast("#777777", "#777777"), 1.0)

    def test_light_theme(self):
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        self.assertFalse(palette.is_dark(p))
        self.assertEqual(p["accent_fg"], "#FFFFFF")
        # selection is darkened until white text reaches 2.6:1
        self.assertGreaterEqual(palette.contrast(p["select"], "#FFFFFF"), 2.6)
        self.assertNotEqual(p["select"], p["accent"])
        # content area is lighter than the window background in light themes
        self.assertGreater(palette.luminance(p["base"]), palette.luminance(p["bg"]))

    def test_dark_theme(self):
        p = palette.derive("#FA8562", "#2B2B2B", "#E4E4E4")
        self.assertTrue(palette.is_dark(p))
        self.assertLess(palette.luminance(p["base"]), palette.luminance(p["bg"]))

    def test_very_light_accent_gets_dark_text(self):
        p = palette.derive("#FFE680", "#F5F5F5", "#303030")
        self.assertNotEqual(p["accent_fg"], "#FFFFFF")

    def test_menu_hover_steps_match(self):
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        a = palette.contrast(p["menu_hover"], p["menu_bg"])
        b = palette.contrast(p["fav_hover"], p["fav_bg"])
        self.assertAlmostEqual(a, b, delta=0.06)

    def test_menubar_hover_darker_than_general_hover(self):
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        self.assertLess(palette.luminance(p["menubar_hover"]), palette.luminance(p["hover"]))

    def test_hover_strength(self):
        base = palette.derive("#FA8562", "#F5F5F5", "#303030")
        strong = palette.derive("#FA8562", "#F5F5F5", "#303030", hover=2.0)
        none = palette.derive("#FA8562", "#F5F5F5", "#303030", hover=0.0)
        self.assertEqual(none["menu_hover"], none["menu_bg"])
        self.assertGreater(palette.contrast(strong["menu_hover"], strong["menu_bg"]),
                           palette.contrast(base["menu_hover"], base["menu_bg"]))
        # light theme: hover lighter, border darker
        self.assertGreater(palette.luminance(base["button_hover"]), palette.luminance(base["button"]))
        self.assertLess(palette.luminance(base["border_hover"]), palette.luminance(base["border_strong"]))
        # dark theme: border gets lighter on hover
        dark = palette.derive("#FA8562", "#2B2B2B", "#E4E4E4")
        self.assertGreater(palette.luminance(dark["border_hover"]), palette.luminance(dark["border_strong"]))
        # a white surface has no room to go lighter, so it goes darker
        white = palette.derive("#FA8562", "#FFFFFF", "#303030")
        self.assertLess(palette.luminance(white["pb_hover"]), palette.luminance(white["bg"]))

    def test_gradient_skews_darker(self):
        top, bottom = palette.gradient("#808080", 1.0)
        base = palette.luminance("#808080")
        self.assertLess(palette.luminance(top) - base, base - palette.luminance(bottom))
        self.assertEqual(palette.gradient("#808080", 0), ("#808080", "#808080"))

    def test_title_gradient_ends_on_toolbar_color(self):
        top, bottom = palette.title_gradient("#E8E8E8", 0.6)
        self.assertEqual(bottom, "#E8E8E8")
        self.assertGreater(palette.luminance(top), palette.luminance(bottom))

    def test_terminal_follows_theme(self):
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = palette.terminal_colors(p, None, None)
        self.assertEqual(t["bg"], p["base"])
        self.assertEqual(t["text"], p["text"])

    def test_readability_warnings(self):
        good = palette.derive("#FA8562", "#F5F5F5", "#303030")
        self.assertEqual(palette.readability_warnings(good), [])
        bad = palette.derive("#39FF14", "#FF2DA6", "#1A1AFF")
        self.assertTrue(palette.readability_warnings(bad))


class ShapeTests(unittest.TestCase):
    def test_full_roundness_is_pill_at_every_size(self):
        for size, (ctl, _, _) in shape.SIZES.items():
            self.assertEqual(shape.shape_tokens(size, 100)["r"], round(ctl / 2))

    def test_window_radius_capped(self):
        self.assertEqual(shape.shape_tokens("large", 100)["r2"], shape.WINDOW_RADIUS_MAX)

    def test_square(self):
        t = shape.shape_tokens("normal", 0)
        self.assertEqual((t["r"], t["r2"], t["r_switch"]), (0, 0, 0))


class SettingsTests(unittest.TestCase):
    def test_defaults_are_valid(self):
        self.assertEqual(settings.validate(defaults()), [])

    def test_partial_file_is_merged(self):
        s = settings.from_dict({"global": {"accent": "2e9e92"}})
        self.assertEqual(s["global"]["accent"], "#2E9E92")
        self.assertEqual(s["global"]["bg"], "#F5F5F5")

    def test_bad_values_are_reported(self):
        with self.assertRaises(settings.SettingsError) as ctx:
            settings.from_dict({"global": {"accent": "orange", "roundness": 140, "size": "huge"}})
        text = " ".join(ctx.exception.problems)
        self.assertIn("global.accent", text)
        self.assertIn("global.roundness", text)
        self.assertIn("global.size", text)

    def test_preset_merges(self):
        s = settings.apply_preset(defaults(), {"name": "x", "panel": {"separate_colors": True, "bg": "#222222"}})
        self.assertTrue(s["panel"]["separate_colors"])
        self.assertEqual(s["panel"]["bg"], "#222222")
        self.assertEqual(s["global"]["accent"], settings.DEFAULTS["global"]["accent"])

    def test_all_builtin_presets_load(self):
        for f in (REPO / "presets").rglob("*.json"):
            with self.subTest(preset=f.name):
                settings.apply_preset(defaults(), json.loads(f.read_text()))


    def test_import_export_folder_remembered(self):
        # Import and Export open where you last were (xl_cheese)
        import os
        from unittest import mock
        home = Path(tempfile.mkdtemp())
        pack = home / "Downloads" / "pack"
        pack.mkdir(parents=True)
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(home / "cfg")}):
            self.assertIsNone(themes.last_folder())
            themes.remember_folder(pack / "xl-a.xltheme")
            self.assertEqual(themes.last_folder(), pack.resolve())
            pack.rmdir()
            self.assertIsNone(themes.last_folder())          # gone: the chooser's own default


    def test_xl_pipette_for_the_swatches(self):
        # a swatch opens xl-Pipette when it's installed: live colours, then
        # the one chosen; Cancel (exit 1): None; won't start: GTK's editor
        import os, stat
        from unittest import mock
        from gi.repository import GLib
        from cheeselooks import pipette
        self.assertEqual(pipette.command("#ABCDEF", "Global: Accent"),
                         ["xl-pipette", "--helper", "--color", "#ABCDEF", "--title", "Global: Accent", "--live"])
        bin_dir = Path(tempfile.mkdtemp())
        fake = bin_dir / "xl-pipette"
        fake.write_text("#!/bin/sh\ncase \"$PIPETTE_MODE\" in\n"
                        "  pick) echo '#112233'; echo '#445566'; exit 0;;\n"
                        "  cancel) echo '#112233'; exit 1;;\n"
                        "  *) exit 2;;\nesac\n")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        path = f"{bin_dir}:{os.environ.get('PATH', '')}"
        for mode, want in (("pick", [("live", "#112233"), ("live", "#445566"), ("done", "#445566")]),
                           ("cancel", [("live", "#112233"), ("done", None)]),
                           ("broken", [("failed",)])):
            with mock.patch.dict(os.environ, {"PATH": path, "PIPETTE_MODE": mode}):
                self.assertTrue(pipette.available())
                loop, got = GLib.MainLoop(), []
                def end(*a):
                    got.append(a)
                    loop.quit()
                pipette.Session("#ABCDEF", "x", live=lambda c: got.append(("live", c)),
                                done=lambda c: end("done", c), failed=lambda: end("failed"))
                GLib.timeout_add(5000, loop.quit)
                loop.run()
                self.assertEqual(got, want, mode)
        with mock.patch.dict(os.environ, {"PATH": str(Path(tempfile.mkdtemp()))}):
            self.assertFalse(pipette.available())
        # the line to copy: the whole of it, PPA included, for everyone
        # ";": a broken source elsewhere makes apt update fail, and "&&" then
        # skipped the install
        # three lines shown, one command to the shell (each but the last ends
        # in a backslash), so add-apt-repository's "Press Enter" can't swallow
        # the next line
        self.assertEqual(pipette.INSTALL_COMMAND, "sudo add-apt-repository ppa:xl-cheese/xl-apps; \\\n"
                                                  "sudo apt update; \\\n"
                                                  "sudo apt install xl-pipette")
        prelude = ('sudo() { if [ "$1" = add-apt-repository ]; then read -r a; echo "read [$a]"; '
                   'else echo "ran $*"; fi; }\n')
        import subprocess
        out = subprocess.run(["bash"], input=prelude + pipette.INSTALL_COMMAND + "\n\n",
                             capture_output=True, text=True).stdout
        self.assertEqual(out.split("\n")[:3], ["read []", "ran apt update", "ran apt install xl-pipette"])


    def test_import_asks_about_a_name_you_have(self):
        # name_clash() tells the app to ask; keep both, or replace yours and
        # its style; a built-in is never replaced (xl_cheese)
        import os, zipfile
        from unittest import mock
        home = Path(tempfile.mkdtemp())
        env = {"XDG_DATA_HOME": str(home / "data"), "XDG_CONFIG_HOME": str(home / "cfg")}
        def pack(name, style_text, theme="Gruv Test", style="Gruv-Test"):
            f = home / f"{name}.xltheme"
            with zipfile.ZipFile(f, "w") as z:
                z.writestr("theme.json", json.dumps({"format": 1, "name": theme, "style_included": True,
                                                     "settings": {"style": {"name": style}}}))
                z.writestr("style/style.toml", style_text)
            return f
        old = pack("old", 'name = "Gruv-Test"\ndescription = "old"\n')
        new = pack("new", 'name = "Gruv-Test"\ndescription = "new"\n')
        with mock.patch.dict(os.environ, env):
            self.assertEqual(themes.name_clash(old), ("Gruv Test", None, "Gruv Test"))
            self.assertEqual(themes.import_file(old)[0], "Gruv Test")
            self.assertEqual(themes.name_clash(new), ("Gruv Test", "yours", "Gruv Test (2)"))
            style_file = paths.style_dirs()[0] / "gruv-test" / "style.toml"
            # keep both: a copy, and your style stays
            self.assertEqual(themes.import_file(new, "keep")[0], "Gruv Test (2)")
            self.assertIn('"old"', style_file.read_text())
            # replace: the same theme, the file's style
            name, notes = themes.import_file(new, "replace")
            self.assertEqual(name, "Gruv Test")
            self.assertIn('"new"', style_file.read_text())
            self.assertEqual(sorted(n for n, _f, b in themes.list_themes() if not b), ["Gruv Test", "Gruv Test (2)"])
            # a built-in: both kept, whatever was asked
            builtin = pack("builtin", 'name = "Gruv-Test"\n', theme="xl-Classic")
            self.assertEqual(themes.name_clash(builtin)[1], "builtin")
            self.assertEqual(themes.import_file(builtin, "replace")[0], "xl-Classic (2)")
            # two names, one file name: the import doesn't write over the other
            other = pack("other", 'name = "Gruv-Test"\n', theme="gruv test")
            self.assertEqual(themes.import_file(other)[0], "gruv test")
            self.assertEqual({n for n, _f, b in themes.list_themes() if not b},
                             {"Gruv Test", "Gruv Test (2)", "xl-Classic (2)", "gruv test"})


class StyleTests(unittest.TestCase):
    def test_builtin_styles_are_clean(self):
        builtin = sorted((REPO / "styles").iterdir())
        paths = builtin + sorted((REPO / "docs" / "examples").iterdir())
        self.assertGreaterEqual(len(paths), 5)
        for path in paths:
            with self.subTest(style=path.name):
                st = styles.load(path)
                self.assertEqual(st.warnings, [])
                if path in builtin:
                    self.assertEqual(st.name, path.name)   # folder name matches the style's name
                tokens.build(defaults(), st)           # and it builds

    def test_raised_edge_has_all_layers_for_gtk_one_for_cinnamon(self):
        st = styles.Style(name="Fixture", path=None)
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 50)
        self.assertEqual(t["w.button.shadow"].count("rgba("), 3)
        self.assertEqual(t["w.button.st_shadow"].count("rgba("), 1)
        self.assertTrue(t["w.button.st_shadow"].startswith("inset 0 1px"))  # highlight kept first

    def test_seam_shadow_draws_the_shared_edge_in_the_border_color(self):
        st = styles.load(DEFAULT_STYLE)
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 50)
        for state in ("hover_", "pressed_"):
            seam = t[f"w.linked.{state}seam_shadow"]
            self.assertTrue(seam.startswith(f"1px 0 0 0 {t[f'w.linked.{state}border']}"))
            inset = t[f"w.linked.{state}inset_shadow"]
            if inset != "none":
                self.assertTrue(seam.endswith(inset))

    def test_panel_button_colors_default_to_the_panel_palette(self):
        st = styles.Style(name="Fixture", path=None)   # built-in widget defaults only
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 50)
        self.assertEqual(t["w.panel_button.color"], p["pb_rest"])
        self.assertEqual(t["w.panel_button.selected_color"], p["accent"])
        self.assertEqual(t["w.panel_button.selected_border"], p["accent_press"])
        table = tokens.build(defaults(), st)
        self.assertEqual(table["panel.w.panel_button.selected_fg"], table["panel.accent_fg"])
        self.assertEqual(table["panel.w.panel_button.color_top"], table["panel.pb_rest_top"])

    def test_style_can_set_panel_button_colors(self):
        st = styles.Style(name="Fixture", path=None,
                          widgets={"panel_button": {"color": "mix(bg, text, 0.08)",
                                                    "selected_color": "mix(bg, text, 0.30)"}})
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 50)
        self.assertEqual(t["w.panel_button.color"], palette.mix(p["bg"], p["text"], 0.08))
        self.assertNotEqual(t["w.panel_button.selected_color"], p["accent"])
        table = tokens.build(defaults(), st)
        self.assertEqual(table["panel.w.panel_button.selected_fg"], table["panel.text"])

    def test_default_hovers(self):
        """Text fields, checked checks and switches answer the pointer in every theme."""
        t = tokens.build(defaults(), styles.Style(name="Fixture", path=None))
        self.assertNotEqual(t["w.entry.hover_border"], t["w.entry.border"])
        self.assertNotEqual(t["trough_hover"], t["trough"])
        st = styles.Style(name="Fixture", path=None,
                          widgets={"entry": {"edge": "sunken", "hover_edge": "focus"}})
        self.assertNotEqual(tokens.build(defaults(), st)["w.entry.hover_border"], t["w.entry.border"])
        for gtk in ("gtk-3.0", "gtk-4.0"):
            css = (paths.templates_dir() / gtk / "xl.css.tmpl").read_text()
            for token in ("trough_hover", "accent_hover_grad"):
                self.assertIn("{{" + token + "}}", css, gtk)
        self.assertIn("{{w.entry.hover_border}}", (paths.templates_dir() / "gtk-4.0" / "xl.css.tmpl").read_text())

    def test_outlined_hovers(self):
        """menu_item / sidebar_row edges and the main menu's [panel] edges: a line
        inside the item; flat (the default) draws nothing."""
        plain = tokens.build(defaults(), styles.Style(name="Fixture", path=None))
        for k in ("w.menu_item.hover_ring", "w.sidebar_row.hover_ring", "w.sidebar_row.selected_ring",
                  "menu.w.menu_item.hover_st_ring", "menu.main_hover_ring", "menu.category_ring"):
            self.assertEqual(plain[k], "none", k)
        d = Path(tempfile.mkdtemp())
        (d / "style.toml").write_text(
            'name = "T"\n[edges.line]\nborder = "accent"\n'
            '[widgets]\nmenu_item = { hover_edge = "line" }\n'
            'sidebar_row = { hover_edge = "line", selected_border = "accent" }\n'
            '[panel]\nmenu_hover_edge = "line"\nmenu_category_edge = "line"\nmenu_see_through = true\n')
        st = styles.load(d)
        t = tokens.build(defaults(), st)
        line = f"inset 0 0 0 1px {t['accent']}"
        for k in ("w.menu_item.hover_ring", "w.menu_item.hover_g4_ring", "w.sidebar_row.hover_ring",
                  "w.sidebar_row.selected_ring", "menu.main_hover_ring", "menu.category_ring"):
            self.assertTrue(t[k].startswith(line), k)
        self.assertEqual(t["sidebar_hover"], plain["sidebar_hover"])      # colors: the theme's unless set
        self.assertEqual(t["sidebar_select_fg"], t["accent_fg"])
        st = styles.Style(name="F", path=None, widgets={"sidebar_row": {
            "hover_color": "mix(sidebar, accent, 0.2)", "selected_color": "mix(sidebar, accent, 0.3)"}})
        c = tokens.build(defaults(), st)
        self.assertEqual(c["sidebar_hover"], palette.mix(c["sidebar"], c["accent"], 0.2))
        self.assertEqual(c["sidebar_select"], palette.mix(c["sidebar"], c["accent"], 0.3))
        self.assertEqual(c["sidebar_select_fg"], c["text"])              # light face: the text reads
        self.assertIn("{{sidebar_select_fg}}", (paths.templates_dir() / "gtk-3.0" / "xl.css.tmpl").read_text())
        self.assertTrue(t["menu.main_hover"].startswith("rgba("))
        self.assertTrue(t["menu.category"].startswith("rgba("))
        (d / "style.toml").write_text('name = "T"\n[panel]\nmenu_hover_edge = "nope"\n')
        with self.assertRaises(styles.StyleError):
            styles.load(d)
        (d / "style.toml").write_text('name = "T"\n[panel]\nmenu_see_through = "yes"\n')
        with self.assertRaises(styles.StyleError):
            styles.load(d)

    def test_overlay(self):
        """A see-through tint looks exactly like the color over its background."""
        for color, under in (("#E0E0E0", "#F5F5F5"), ("#4A4A4A", "#303030"), ("#FA8562", "#303030")):
            m = __import__("re").match(r"rgba\((\d+), (\d+), (\d+), ([\d.]+)\)", palette.overlay(color, under))
            r, g, b, a = int(m[1]), int(m[2]), int(m[3]), float(m[4])
            got = [round(c * a + u * (1 - a)) for c, u in zip((r, g, b), palette.to_rgb(under))]
            for x, y in zip(got, palette.to_rgb(color)):
                self.assertLessEqual(abs(x - y), 2)

    def test_tooltip_text_reads(self):
        """A tooltip color of your own, text left to the theme: readable on it
        (xl-Cakewalk Dark's light tooltip kept the light text)."""
        s = defaults()
        s["global"].update(bg="#211F21", text="#F5F5F5")
        s["details"]["tooltips"].update(custom=True, bg="#FAEEEB")
        t = tokens.build(s, styles.Style(name="Fixture", path=None))
        self.assertGreaterEqual(palette.contrast(t["tooltip.text"], t["tooltip.bg"]), 4.5)
        s["details"]["tooltips"]["text"] = "#FF0000"                  # yours stays yours
        self.assertEqual(tokens.build(s, styles.Style(name="Fixture", path=None))["tooltip.text"], "#FF0000")

    def test_disabled_header_buttons_stay_flat(self):
        """A greyed-out header bar button stays flat (the dimmed button face
        outranked "flat until hovered": a faint box in GNOME Screenshot)."""
        for gtk, sel in (("gtk-3.0", "headerbar button:disabled"), ("gtk-4.0", "headerbar button:not(.osd):disabled")):
            css = (paths.templates_dir() / gtk / "xl.css.tmpl").read_text()
            i = css.index(sel)
            self.assertIn("background-image: none;", css[i:css.index("; }", i) + 3], gtk)

    def test_style_palette(self):
        """[palette]: surfaces worked out from your colors (Minted Dark's header,
        base and sidebar), following the background; a fixed color is refused."""
        d = Path(tempfile.mkdtemp())
        (d / "style.toml").write_text('name = "T"\n[palette]\nheader = "darker(bg, 0.26)"\n'
                                      'base = "bg"\nsidebar = "darker(bg, 0.04)"\n')
        st = styles.load(d)
        s = defaults()
        s["global"].update(bg="#2E2E33", text="#DADADA")
        t = tokens.build(s, st)
        self.assertEqual((t["header"], t["base"], t["sidebar"]), ("#222226", "#2E2E33", "#2C2C31"))
        s["global"]["bg"] = "#3A2E33"                       # another background: they follow
        t = tokens.build(s, st)
        self.assertEqual(t["base"], "#3A2E33")
        self.assertEqual(t["header"], palette.darker("#3A2E33", 0.26))
        (d / "style.toml").write_text('name = "T"\n[palette]\nheader = "#222226"\n')
        with self.assertRaises(styles.StyleError):
            styles.load(d)

    def test_no_restart_on_wayland(self):
        """On Wayland Cinnamon can't restart (Mint 27 beta): not asked, and the
        app says window borders change at the next login."""
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"XDG_SESSION_TYPE": "wayland"}), \
                mock.patch("subprocess.run") as run:
            self.assertEqual(reload.restart_cinnamon(), reload.LOGIN_NEEDED)
            run.assert_not_called()
        with mock.patch.dict(os.environ, {"XDG_SESSION_TYPE": "x11"}, clear=False):
            os.environ.pop("WAYLAND_DISPLAY", None)
            self.assertFalse(reload.wayland())

    def test_gtk_drawn_title_bars(self):
        """Title bars GTK draws itself (windows without a header bar on Wayland)
        get the title bar height and our button sizes (Mint-Y's base gave them
        32x24 buttons with a more specific rule)."""
        css = (paths.templates_dir() / "gtk-3.0" / "xl.css.tmpl").read_text()
        self.assertIn(".csd headerbar.default-decoration, .csd .titlebar.default-decoration {\n"
                      "  min-height: {{wb.height_inner}}px; }", css)
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        self.assertIn(".csd headerbar.default-decoration button.titlebutton", t["titlebuttons.css"])

    def test_wayland_keeps_login_button_images(self):
        """On Wayland, Muffin draws older apps' title bars from the theme loaded at
        login: an Apply keeps the earlier button images until the next login."""
        import os
        from unittest import mock
        root = Path(tempfile.mkdtemp())
        theme, good = root / "themes" / "Theme-Roller", root / "last-good"
        s = defaults()
        s["window_borders"]["button_style"] = "classic"
        t1 = tokens.build(s, styles.load(DEFAULT_STYLE))
        s2 = copy.deepcopy(s)
        s2["global"]["accent"] = "#3366CC"
        s2["window_borders"]["button_style"] = "drawn"
        t2 = tokens.build(s2, styles.load(DEFAULT_STYLE))
        assets = lambda: {f.name for f in (theme / "gtk-3.0" / "assets").iterdir()}
        env = {"XDG_SESSION_TYPE": "wayland", "XDG_SESSION_ID": "c1"}
        with mock.patch.dict(os.environ, env):
            install.install(paths.templates_dir(), t1, theme, good)
            first = assets()
            install.install(paths.templates_dir(), t2, theme, good)     # same login
            self.assertTrue(first <= assets())
        with mock.patch.dict(os.environ, {**env, "XDG_SESSION_ID": "c2"}):   # a new login
            install.install(paths.templates_dir(), t2, theme, good)
            install.install(paths.templates_dir(), t2, theme, good)
            only_now = assets()
        clean = root / "clean"
        install.build(paths.templates_dir(), t2, clean)
        self.assertEqual(only_now, {f.name for f in (clean / "gtk-3.0" / "assets").iterdir()})
        self.assertTrue(first - only_now)              # the earlier images are gone after a login
        with mock.patch.dict(os.environ, {"XDG_SESSION_TYPE": "x11", "XDG_SESSION_ID": "c3"}):
            os.environ.pop("WAYLAND_DISPLAY", None)
            install.install(paths.templates_dir(), t1, theme, good)
            install.install(paths.templates_dir(), t2, theme, good)     # X11: Cinnamon restarts
            self.assertEqual(assets(), only_now)

    def test_velocitty_palette(self):
        """Velocitty (Mint 27's terminal): a Theme Roller palette from the theme,
        switched to the first time, kept when you pick another, your previous
        palette back when our colors come out. Velocitty reads it as it reads
        its own (a [Palette] section used for light and dark)."""
        import os
        from unittest import mock
        home = Path(tempfile.mkdtemp())
        store = {"palette": "Espresso"}
        def get(schema, key):
            return f"'{store[key]}'" if schema == velocitty.SCHEMA else None
        def set_value(schema, key, value):
            store[key] = value
            return True
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": str(home / "data"), "XDG_CONFIG_HOME": str(home / "cfg")}), \
                mock.patch.object(reload, "available", return_value=True), \
                mock.patch.object(reload, "get", side_effect=get), \
                mock.patch.object(reload, "set_value", side_effect=set_value):
            velocitty.enable(t)
            self.assertEqual(store["palette"], "Theme Roller")
            text = velocitty.palette_file().read_text()
            for key in ("Foreground", "Background", "Titlebar", "Color16", "Admin", "Remote", "Yellow"):
                self.assertIn(f"\n{key}=", text)
            self.assertIn(f"Titlebar={t['wb.title']}", text)
            store["palette"] = "Nord"                     # you pick another: kept
            velocitty.enable(t)
            self.assertEqual(store["palette"], "Nord")
            store["palette"] = "Theme Roller"
            velocitty.disable()                           # colors out: yours back
            self.assertEqual(store["palette"], "Espresso")
            self.assertFalse(velocitty.palette_file().exists())

    def test_velocitty_title_gradient_shape(self):
        # the header bar gets the title bar's own shape (glass: 4 stops), as
        # light and shade over its palette color (xl_cheese: GummyGruv), and the
        # unfocused bar the unfocused gradient; drawn over the title color, each
        # stop lands within a few steps of the real one (Bottoms Up's dip too,
        # which also shifts the hue)
        import re

        def drawn(css, base):
            out = []
            for rgb, a, o in re.findall(r"rgba\((\d+, \d+, \d+), ([\d.]+)\) ([\d.]+)%", css):
                over = [int(v) for v in rgb.split(", ")]
                out.append((float(o) / 100, [round(o_ * float(a) + b_ * (1 - float(a)))
                                              for o_, b_ in zip(over, palette.to_rgb(base))]))
            return out

        cases = [("#357679", "0:#729FA1 0.5:#417E81 0.5:#357679 1:#4D8689"),       # glass
                 ("#EFE7CA", "0:#F7F4E5 0.12:#E9DDB5 1:#EFE7CA"),                     # inverted
                 ("#055B6B", "0:#41828F 1:#055B6B")]                                  # smooth
        for base, stops in cases:
            t = {"wb.title": base, "wb.title_stops": stops}
            got = drawn(velocitty.gloss_css(t), base)
            want = [(float(o), palette.to_rgb(c)) for o, c in (x.split(":") for x in stops.split())]
            self.assertEqual([o for o, _c in got], [o for o, _c in want])
            for (_o, g), (_o2, w) in zip(got, want):
                self.assertLessEqual(max(abs(x - y) for x, y in zip(g, w)), 10, (stops, g, w))
        t = {"wb.title": "#357679", "wb.title_stops": "0:#729FA1 1:#357679",
             "wb.unfocused": "#357679", "wb.unfocused_stops": "0:#5F9395 1:#357679"}
        self.assertNotEqual(velocitty.gloss_css(t), velocitty.gloss_css(t, unfocused=True))
        self.assertEqual(velocitty.gloss_css({"wb.title": "#E5E3E3", "wb.title_stops": "0:#E5E3E3 1:#E5E3E3"}), "none")

    def test_velocitty_opacity(self):
        """Velocitty opacity (Terminal tab): the palette's Background with its
        alpha, and only the terminal's own layer painted (Velocitty paints its
        background three times over, which looked solid)."""
        from unittest import mock
        s = defaults()
        s["terminal"]["velocitty_opacity"] = 85
        t = tokens.build(s, styles.load(DEFAULT_STYLE))
        self.assertIn(f"Background={t['term.bg']}D9\n", velocitty.palette_text(t))
        with mock.patch.object(velocitty, "installed", return_value=True):
            css = velocitty.opacity_css(t)
        self.assertIn("window.terminal vte-terminal { background-color: transparent; }", css)
        self.assertIn("inset 0 0 0 6px rgba(", css)
        self.assertIn(", 0.85);", css)
        s["terminal"]["velocitty_opacity"] = 100                  # the default: as before
        t = tokens.build(s, styles.load(DEFAULT_STYLE))
        self.assertIn(f"Background={t['term.bg']}\n", velocitty.palette_text(t))
        with mock.patch.object(velocitty, "installed", return_value=True):
            self.assertEqual(velocitty.opacity_css(t), "")
        s["terminal"]["velocitty_opacity"] = 20                   # out of range
        with self.assertRaises(settings.SettingsError):
            settings.from_dict(s)

    def test_velocitty_window_css(self):
        """Velocitty's window in the theme's style, in the GTK 4 file: the
        palette's session colors kept (root red, remote blue), the theme's
        gradient over them, a tab strip apart from the header bar, and the
        theme's window buttons only on Velocitty in Colors mode."""
        import os
        from unittest import mock
        home = Path(tempfile.mkdtemp())
        s = defaults()
        s["window_borders"]["title_gradient"] = 30
        t = tokens.build(s, styles.load(DEFAULT_STYLE))
        store = {"palette": "Theme Roller", "color-scheme": "dark"}
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": str(home)}), \
                mock.patch.object(reload, "available", return_value=True), \
                mock.patch.object(reload, "get", side_effect=lambda sc, k: f"'{store[k]}'" if sc == velocitty.SCHEMA else None):
            f = velocitty.palette_file()
            f.parent.mkdir(parents=True)
            f.write_text(velocitty.palette_text(t))
            css = velocitty.gtk4_css(t, t["titlebuttons4.css"])
            block = gtk4.block(paths.templates_dir(), t, css_variables=False)          # Colors
            full_block = gtk4.block(paths.templates_dir(), t, css_variables=False, full=True)
        self.assertIn("window.admin headerbar", css)
        self.assertIn("window.remote headerbar", css)
        self.assertIn("linear-gradient(to bottom, rgba(255, 255, 255, 0.3", css)   # the gradient, see-through
        self.assertIn("window.terminal tabbar .box", css)
        # libadwaita's unfocused fade of the top bar is off: it let the top bar's gradient show through
        self.assertIn("window.terminal toolbarview > .top-bar:backdrop > windowhandle { filter: none; }", css)
        self.assertIn("window.terminal windowcontrols", css)
        self.assertNotIn("\nwindowcontrols", css)                    # Velocitty's windows only
        self.assertNotIn("window.maximized window.terminal", css)
        self.assertEqual(velocitty.scope_to_velocitty("window.maximized windowcontrols > button,\nheaderbar windowcontrols {"),
                         "window.terminal.maximized windowcontrols > button,\nwindow.terminal headerbar windowcontrols {")
        self.assertNotIn("window.terminal", block)           # Colors mode: its palette only
        self.assertIn("window.terminal headerbar", full_block)
        # a colored tab keeps the tab style's edges under its colored line (full styling)
        from cheeselooks import tabs as tabs_mod
        rest = tabs_mod.adw_edges(t)["rest"]
        if rest != "none":
            self.assertIn(f"window.terminal tabbar tab.admin {{ box-shadow: inset 0 -3px 0 ", full_block)
            self.assertIn(rest, full_block.split("window.terminal tabbar tab.admin {")[1].split("}")[0])
        # in a session color the buttons' faces are a see-through wash, glyphs kept
        self.assertIn("window.admin windowcontrols > button:not(.osd)", css)
        self.assertIn("rgba(255, 255, 255, 0.28)", css)                # the hover wash (flat at rest)
        self.assertIn("window.admin headerbar button:not(.osd)", css)
        washed = [r for r in css.split("}") if "window.admin windowcontrols" in r and ".minimize" in r
                  and "background-image" in r]
        self.assertTrue(washed and all("url(" in r for r in washed))
        # the close button's own hover, restated in session colors (their rest rule outranked it)
        self.assertIn("window.admin windowcontrols > button:not(.osd).close:hover", css)
        self.assertEqual(velocitty.gtk4_css(t), "")                  # not installed: nothing

    def test_old_watcher_replaced(self):
        """A watcher from another Theme Roller (an older package's, which didn't
        know the name Theme-Roller and took our colors out after every Apply)
        is replaced by Apply; ours is left running."""
        from unittest import mock
        with mock.patch.object(watch, "running", side_effect=[True, False]), \
                mock.patch.object(watch, "_same_watcher", return_value=False), \
                mock.patch.object(watch, "_stop") as stop, \
                mock.patch("subprocess.Popen") as popen, \
                mock.patch.object(watch, "system_autostart_file", return_value=Path("/nonexistent")), \
                mock.patch.object(watch, "autostart_file", return_value=Path(tempfile.mkdtemp()) / "a.desktop"):
            log = watch.enable()
        stop.assert_called_once()
        popen.assert_called_once()
        self.assertTrue(any("replaced" in line for line in log))
        with mock.patch.object(watch, "running", return_value=True), \
                mock.patch.object(watch, "_same_watcher", return_value=True), \
                mock.patch.object(watch, "_stop") as stop, mock.patch("subprocess.Popen") as popen, \
                mock.patch.object(watch, "system_autostart_file", return_value=Path("/nonexistent")), \
                mock.patch.object(watch, "autostart_file", return_value=Path(tempfile.mkdtemp()) / "a.desktop"):
            watch.enable()
        stop.assert_not_called()
        popen.assert_not_called()

    def test_panel_button_padding(self):
        t = tokens.build(defaults(), styles.Style(name="Fixture", path=None))
        self.assertEqual(t["panel.w.panel_button.padding"], "4")
        st = styles.Style(name="Fixture", path=None, widgets={"panel_button": {"padding": 8}})
        self.assertEqual(tokens.build(defaults(), st)["panel.w.panel_button.padding"], "8")
        self.assertEqual(t["panel.w.panel_button.spacing"], "2")
        st = styles.Style(name="Fixture", path=None, widgets={"panel_button": {"spacing": 0}})
        self.assertEqual(tokens.build(defaults(), st)["panel.w.panel_button.spacing"], "0")
        d = Path(tempfile.mkdtemp())
        (d / "style.toml").write_text('name = "T"\n[widgets]\npanel_button = { padding = 99 }\n')
        with self.assertRaises(styles.StyleError):
            styles.load(d)

    def test_style_can_choose_hover_text(self):
        st = styles.Style(name="Fixture", path=None, widgets={
            "menu_item": {"hover_color": "accent_hover", "hover_fg": "accent_fg"},
            "menubar_item": {"like": "menu_item", "hover_color": "menubar_hover"}})
        t = tokens.build(defaults(), st)
        self.assertEqual(t["w.menu_item.hover_fg"], t["accent_fg"])
        self.assertEqual(t["menu.w.menu_item.hover_fg"], t["menu.accent_fg"])
        # menubar sets its own face, so it doesn't inherit the white text
        self.assertEqual(t["w.menubar_item.hover_fg"], t["text"])
        # without hover_fg the contrast pick stays
        plain = tokens.build(defaults(), styles.Style(name="Fixture", path=None,
                             widgets={"menu_item": {"hover_color": "accent_hover"}}))
        self.assertEqual(plain["w.menu_item.hover_fg"], plain["text"])

    def test_style_panel_color(self):
        base = tokens.build(defaults(), styles.Style(name="Fixture", path=None))
        st = styles.Style(name="Fixture", path=None, panel={"color": "mix(bg, white, 0.4)"})
        t = tokens.build(defaults(), st)
        self.assertEqual(t["panel.panel"], palette.mix(t["panel.bg"], "#FFFFFF", 0.4))
        self.assertNotEqual(t["panel.panel"], base["panel.panel"])
        out = render.render_text("rgba({{panel.panel_rgb}}, {{panel.opacity}})", t)
        self.assertEqual(out, f"rgba({palette.rgb_triplet(t['panel.panel'])}, {t['panel.opacity']})")
        d = Path(tempfile.mkdtemp())
        (d / "style.toml").write_text('name = "T"\n[panel]\ncolor = "nonsense("\n')
        with self.assertRaises(styles.StyleError):
            styles.load(d)

    def test_scrollbar_widget(self):
        t = tokens.build(defaults(), styles.Style(name="Fixture", path=None))
        self.assertEqual(t["w.scrollbar.color"], t["scroll_slider"])
        self.assertEqual(t["w.scrollbar.pressed_color"], t["accent_press"])
        self.assertEqual(t["w.scrollbar.outline"], "transparent")
        st = styles.Style(name="Fixture", path=None, widgets={"scrollbar": {
            "color": "accent", "hover_color": "accent_hover", "border": "accent_press"}})
        t = tokens.build(defaults(), st)
        self.assertEqual(t["w.scrollbar.color"], t["accent"])
        self.assertEqual(t["w.scrollbar.outline"], t["accent_press"])

    def test_scrollbar_mode_follows_mint_unless_chosen(self):
        st = styles.Style(name="Fixture", path=None)
        self.assertEqual(tokens.build(defaults(), st)["scrollbar.mode"], "overlay")
        off = tokens.build(defaults(), st, overlay_scrollbars=False)
        self.assertEqual((off["scrollbar.mode"], off["scrollbar.width"]), ("classic", "10"))
        s = defaults()
        s["details"]["scrollbars"].update(custom=True, mode="overlay")
        self.assertEqual(tokens.build(s, st, overlay_scrollbars=False)["scrollbar.mode"], "overlay")

    def test_scrollbar_radius_includes_the_clear_border(self):
        st = styles.Style(name="Fixture", path=None)
        for r, want in ((0, 4), (50, 6), (100, 9)):      # classic: 10px thumb + 4px clear border
            s = defaults()
            s["details"]["scrollbars"].update(custom=True, mode="classic", roundness=r)
            self.assertEqual(tokens.build(s, st)["scrollbar.r"], str(want), r)

    def test_gtk4_shadows_double_the_blur(self):
        st = styles.Style(name="Fixture", path=None, edges={"raised": {
            "border": "border_strong", "highlight": {"y": 2, "blur": 2, "color": "white", "alpha": 0.6}}})
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 50)
        self.assertIn("inset 0 4px 2px -2px", t["w.button.shadow"])        # GTK 3
        self.assertIn("inset 0 6px 4px -4px", t["w.button.g4_shadow"])     # GTK 4: blur x2
        # GTK 4 inset layers are solid colours (GTK 4.14's GPU renderer draws
        # partly transparent light shadows as solid white)
        self.assertNotIn("rgba(255, 255, 255", t["w.button.g4_shadow"])
        self.assertIn("rgba(255, 255, 255, 0.6)", t["w.button.shadow"])  # GTK 3 unchanged

    def test_tabs_drop_the_page_facing_layer(self):
        sh = ("inset 0 4px 2px -2px rgba(255, 255, 255, 0.6), inset 3px 0 2px -2px rgba(255, 255, 255, 0.5), "
              "inset -5px 0 3px -3px rgba(0, 0, 0, 0.03), inset 0 -5px 3px -3px rgba(0, 0, 0, 0.03)")
        self.assertNotIn("inset 0 4px", tabs.without_side(sh, "top"))       # bottom tabs: no highlight
        self.assertNotIn("inset -5px", tabs.without_side(sh, "right"))      # left tabs: no right edge
        self.assertEqual(len(tabs.split_shadows(tabs.without_side(sh, "bottom"))), 3)
        self.assertEqual(tabs.without_side("none", "top"), "none")
        t = tokens.build(defaults(), styles.load(REPO / "styles" / "xl-Classic"))
        self.assertIn("g4_", "".join(k for k in t if k.startswith("w.button.g4")))
        self.assertNotEqual(t["tabs.css"], t["tabs4.css"])                 # GTK 4 tabs use GTK 4 blur

    def test_glass_gradient(self):
        g = palette.gradient_css("#FFFFFF", "#000000", "glass", 0.6, 0.4)
        stops = g[len("linear-gradient(to bottom, "):-1].split(", ")
        self.assertEqual(stops[0], "#FFFFFF")
        self.assertEqual(stops[2], "#000000 50%")              # the darkest at the middle
        self.assertEqual(stops[3], palette.mix("#000000", "#FFFFFF", 0.4))   # back up, lighter
        self.assertGreater(palette.luminance(stops[3]), palette.luminance("#000000"))
        errors, warnings = styles.check({"name": "G", "gradient_shape": "glass", "glass_return": 0.5})
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        errors, _w = styles.check({"name": "G", "gradient_shape": "glass", "glass_return": 2})
        self.assertTrue(any("glass_return" in e for e in errors))
        _e, warnings = styles.check({"name": "G", "glass_return": 0.5})        # not glass: ignored
        self.assertTrue(any("glass_return" in w for w in warnings))

    def test_split_gradient(self):
        self.assertEqual(palette.gradient_css("#FFFFFF", "#000000"), "linear-gradient(to bottom, #FFFFFF, #000000)")
        split = palette.gradient_css("#FFFFFF", "#000000", "split", 1.0)
        self.assertIn("#FFFFFF 50%", split)                    # step 1: flat top half
        self.assertEqual(split.count("50%"), 2)                # two stops at the middle: the step
        st = styles.Style(name="Fixture", path=None, gradient_shape="split", split_step=0.6)
        t = tokens.build(defaults(), st)
        self.assertIn("50%", t["button_grad"])
        self.assertNotIn("50%", tokens.build(defaults(), styles.Style(name="F", path=None))["button_grad"])
        d = Path(tempfile.mkdtemp())
        (d / "style.toml").write_text('name = "T"\ngradient_shape = "wavy"\n')
        with self.assertRaises(styles.StyleError):
            styles.load(d)

    def test_lift_is_lighter_on_light_and_gentle_on_dark(self):
        light = {"bg": "#F5F5F5", "text": "#303030", "header": "#E8E8E8"}
        self.assertEqual(render.evaluate("lift(header, 0.7)", light), render.evaluate("lighter(header, 0.7)", light))
        dark = {"bg": "#2B2D31", "text": "#E6E6E6", "header": "#3B4252"}
        lifted = render.evaluate("lift(header, 0.7)", dark)
        self.assertLess(palette.luminance(lifted), 0.2)                   # still a dark face
        self.assertGreater(palette.luminance(lifted), palette.luminance("#3B4252"))

    def test_lift_follows_hover_strength(self):
        st = styles.load(DEFAULT_STYLE)
        base = tokens.build(defaults(), st)["w.tab.hover_color"]
        strong = defaults(); strong["global"]["hover_strength"] = 100
        weak = defaults(); weak["global"]["hover_strength"] = 10
        hs, hw = tokens.build(strong, st)["w.tab.hover_color"], tokens.build(weak, st)["w.tab.hover_color"]
        tokens.build(defaults(), st)                          # leave the default scale behind
        self.assertGreater(palette.luminance(hs), palette.luminance(base))
        self.assertLess(palette.luminance(hw), palette.luminance(base))

    def test_title_bar_buttons_follow_a_contrasting_title_bar(self):
        st = styles.load(DEFAULT_STYLE)
        same = tokens.build(defaults(), st)
        self.assertEqual(same["wbp.w.title_button.hover_color"], same["w.title_button.hover_color"])
        s = defaults()
        s["window_borders"].update(separate_colors=True, title_bar="#3B4252", title_text="#ECEFF4")
        t = tokens.build(s, st)
        self.assertLess(palette.luminance(t["wbp.w.title_button.hover_color"]), 0.2)   # dark, not light

    def test_claude_tabs_and_preset(self):
        st = styles.Style(name="Fixture", path=None, widgets={"tab": {"tab_kind": "claude"}})
        t = tokens.build(defaults(), st)
        self.assertIn("radial-gradient(ellipse 16px 3px at 50% 0", t["tabs.css"])   # top tabs: bar on top
        self.assertIn("at 50% 100%", t["tabs.css"])                                 # bottom tabs: on the bottom
        self.assertIn("radial-gradient", t["tabs_adw.css"])                         # libadwaita tab bar too
        preset = json.loads((REPO / "presets" / "global" / "claude.json").read_text())
        p = palette.derive(preset["global"]["accent"], preset["global"]["bg"], preset["global"]["text"])
        self.assertGreaterEqual(palette.contrast(p["text"], p["bg"]), 7)
        self.assertGreaterEqual(palette.contrast(p["accent_fg"], p["accent"]), 4.5)  # text on accent readable

    def test_panel_marker(self):
        p = palette.derive(settings.DEFAULTS["global"]["accent"], "#F5F5F5", "#303030")
        none = tokens.build(defaults(), styles.Style(name="Fixture", path=None))
        self.assertNotIn("box-shadow", none["panel_marker.css"])
        for kind, want in (("line", "inset 0 -3px 0 0 "),
                           ("glow", "inset 0 -30px 20px -20px rgba(")):
            st = styles.Style(name="Fixture", path=None,
                              widgets={"panel_button": {"active_marker": kind,
                                                        "selected_color": "mix(bg, text, 0.3)"}})
            t = tokens.build(defaults(), st, panel_height=40)
            self.assertIn(want, t["panel_marker.css"])
            self.assertIn(":focus", t["panel_marker.css"])
        # on an accent face the marker uses the darker accent so it still shows
        st = styles.Style(name="Fixture", path=None, widgets={"panel_button": {"active_marker": "line"}})
        self.assertIn(p["accent_press"], tokens.build(defaults(), st)["panel_marker.css"])

    def test_title_buttons_have_nothing_at_rest(self):
        st = styles.load(DEFAULT_STYLE)
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 50)
        self.assertEqual(t["w.title_button.border"], "transparent")
        self.assertEqual(t["w.title_button.shadow"], "none")
        self.assertNotEqual(t["w.title_button.hover_shadow"], "none")
        self.assertEqual(t["w.close_button.hover_color"], p["accent"])

    def test_depth_zero_is_flat(self):
        st = styles.load(DEFAULT_STYLE)
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 0)
        self.assertEqual(t["w.button.shadow"], "none")

    def test_depth_scales_alpha(self):
        st = styles.Style(name="Fixture", path=None)
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        lo = styles.widget_tokens(st, p, 25)["w.button.shadow"]
        hi = styles.widget_tokens(st, p, 100)["w.button.shadow"]
        self.assertIn("0.3)", lo)   # highlight 0.6 × 0.5
        self.assertIn(", 1)", hi)   # highlight 0.6 × 2, capped at 1

    def test_float_accent_shadow_is_tinted(self):
        st = styles.load(FLOAT_STYLE)
        p = palette.derive("#2F7DE1", "#EEF1F5", "#2A3140")
        t = styles.widget_tokens(st, p, 60)
        self.assertIn(palette.rgb_triplet("#2F7DE1"), t["w.suggested.shadow"])
        self.assertEqual(t["w.suggested.border"], "transparent")

    def test_menu_item_hover_color(self):
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        cheese = styles.widget_tokens(styles.load(DEFAULT_STYLE), p, 50)
        flt = styles.widget_tokens(styles.load(FLOAT_STYLE), p, 50)
        self.assertEqual(cheese["w.menu_item.hover_color"], p["menu_hover"])
        self.assertEqual(flt["w.menu_item.hover_color"], p["select"])

    def test_check_reports_problems(self):
        errors, warnings = styles.check({
            "name": "Broken",
            "edges": {"raised": {"border": "chartreuse", "shadow": {"y": 1}}},
            "widgets": {"button": {"edge": "missing"}, "gizmo": {}, "combo": {"like": "combo"}},
        })
        joined = " ".join(errors)
        self.assertIn("edges.raised.border", joined)
        self.assertIn("needs a color", joined)
        self.assertIn("doesn't exist", joined)
        self.assertIn("circle", joined)
        self.assertTrue(any("gizmo" in w for w in warnings))

    def test_surface_layers_adapt_to_darker_buttons(self):
        st = styles.Style(name="X", path=None, edges={"raised": {
            "border": "border_strong",
            "highlight": {"y": 1, "color": "white", "alpha": 0.6},
            "shadow": {"y": 1, "blur": 2, "color": "black", "alpha": 0.1}}})
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 50)
        normal = t["w.button.shadow"].split(", 0 1px 2px")[0]
        coral = t["w.suggested.shadow"].split(", 0 1px 2px")[0]
        self.assertIn("0.6)", normal)                  # as written on the normal button
        self.assertNotIn("0.6)", coral)                # toned down on coral
        self.assertIn("0 1px 2px rgba(0, 0, 0, 0.1)", t["w.suggested.shadow"])  # drop shadow unchanged
        st.edges["raised"]["highlight"]["adaptive"] = False
        t = styles.widget_tokens(st, p, 50)
        self.assertIn("rgba(255, 255, 255, 0.6)", t["w.suggested.shadow"])

    def test_adapt_strength_and_destructive(self):
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        edges = {"raised": {"border": "border_strong", "highlight": {"y": 1, "color": "white", "alpha": 0.6}}}
        full = styles.Style(name="X", path=None, edges=edges, adapt_strength=1.0)
        soft = styles.Style(name="X", path=None, edges=edges, adapt_strength=0.6)
        none = styles.Style(name="X", path=None, edges=edges, adapt_strength=0.0)
        a = lambda st, w: float(styles.widget_tokens(st, p, 50)[f"w.{w}.shadow"].split(", ")[-1].rstrip(")"))
        self.assertLess(a(full, "suggested"), a(soft, "suggested"))
        self.assertEqual(a(none, "suggested"), 0.6)
        self.assertLess(a(soft, "destructive"), 0.6)   # red buttons adapt too
        errors, _ = styles.check({"name": "X", "edges": {"raised": {
            "highlight": {"y": 1, "color": "white", "alpha": 0.5, "adaptive": False}}}})
        self.assertEqual(errors, [])   # adaptive = false is accepted
        errors, _ = styles.check({"name": "X", "adapt_strength": 2})
        self.assertTrue(errors)

    def test_style_defaults(self):
        s = settings.apply_style_defaults(defaults(), {"roundness": 30, "gradient": 5, "depth": 70})
        self.assertEqual((s["global"]["roundness"], s["global"]["gradient"], s["style"]["depth"]), (30, 5, 70))
        self.assertTrue(s["panel"]["panel_shape"]["follow_global"])
        s = settings.apply_style_defaults(defaults(), {"roundness": 30, "panel_gradient": 40,
                                                      "panel_label_weight": "regular", "menu_opacity": 90})
        ps = s["panel"]["panel_shape"]
        self.assertEqual((ps["follow_global"], ps["roundness"], ps["gradient"]), (False, 30, 40))
        self.assertTrue(s["panel"]["menu_shape"]["follow_global"])
        self.assertEqual((s["panel"]["label_weight"], s["panel"]["menu_opacity"]), ("regular", 90))
        errors, warnings = styles.check({"name": "X", "defaults": {"panel_label_weight": "heavy",
                                                                   "panel_opacity": 10, "nope": 1}})
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("nope" in w for w in warnings))

    def test_fresh_install_uses_style_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "missing.json"
            theme = Path(tmp) / "xl-Cheeselooks"
            rc = cli.main(["apply", "--settings", str(cfg), "--theme-dir", str(theme), "--no-save"])
            self.assertEqual(rc, 0)
            saved = json.loads((Path(tmp) / ".xl-Cheeselooks.settings.json").read_text())
            st = styles.load(DEFAULT_STYLE)
            self.assertEqual(saved["global"]["roundness"], st.defaults["roundness"])

    def test_linked_widget(self):
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        base = styles.Style(name="X", path=None)
        t = styles.widget_tokens(base, p, 50)
        self.assertEqual(t["w.linked.hover_border"], t["w.button.hover_border"])   # copies button by default
        tuned = styles.Style(name="X", path=None,
                             edges={"linked_hover": {"border": "darker(border_hover, 0.3)"}},
                             widgets={"linked": {"like": "button", "hover_edge": "linked_hover"}})
        t2 = styles.widget_tokens(tuned, p, 50)
        self.assertEqual(t2["w.linked.hover_border"], palette.darker(p["border_hover"], 0.3))
        self.assertEqual(t2["w.button.hover_border"], t["w.button.hover_border"])  # buttons unchanged

    def test_focus_ring(self):
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        self.assertEqual((t["focus.style"], t["focus.width"]), ("dashed", "1"))
        s = defaults()
        s["details"]["focus_ring"].update({"custom": True, "width": 0})
        self.assertEqual(tokens.build(s, styles.load(DEFAULT_STYLE))["focus.style"], "none")

    def test_sides_layer(self):
        st = styles.Style(name="X", path=None, edges={"raised": {
            "border": "border_strong",
            "highlight": {"y": 1, "color": "white", "alpha": 0.6},
            "sides": {"color": "white", "alpha": 0.5}}})
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 50)
        self.assertIn("inset 1px 0 0 rgba(255, 255, 255, 0.5), inset -1px 0 0 rgba(255, 255, 255, 0.5)",
                      t["w.button.shadow"])
        self.assertNotIn("-1px 0 0", t["w.button.st_shadow"])  # Cinnamon keeps one layer only
        self.assertEqual(styles.check({"name": "X", "edges": {"raised": {
            "sides": {"color": "white", "alpha": 0.5}}}})[0], [])
        st = styles.Style(name="X", path=None, edges={"raised": {
            "border": "border_strong",
            "highlight": {"y": 2, "color": "white", "alpha": 0.6, "adaptive": False},
            "left": {"x": 2, "blur": 2, "color": "white", "alpha": 0.6, "adaptive": False},
            "right": {"color": "black", "alpha": 0.3, "adaptive": False},
            "shade": {"y": -2, "blur": 2, "color": "black", "alpha": 0.3, "adaptive": False}}})
        t = styles.widget_tokens(st, p, 50)["w.button.shadow"]
        self.assertIn("inset 4px 0 2px -2px rgba(255, 255, 255, 0.6)", t)  # left, fading, kept off top/bottom
        self.assertIn("inset -1px 0 0 rgba(0, 0, 0, 0.3)", t)            # right, crisp
        self.assertIn("inset 0 -4px 2px -2px rgba(0, 0, 0, 0.3)", t)      # bottom, fading, kept off the sides
        _, warnings = styles.check({"name": "X", "edges": {"raised": {
            "sides": {"y": 1, "color": "white", "alpha": 0.5}}}})
        self.assertTrue(any("width is x" in w for w in warnings))

    def test_color_expressions_in_styles(self):
        errors, _ = styles.check({"name": "X", "edges": {"raised": {"border": "darker(border_strong, 0.1)"}}})
        self.assertEqual(errors, [])
        errors, _ = styles.check({"name": "X", "edges": {"raised": {"border": "darker(nope, 0.1)"}}})
        self.assertTrue(errors)
        st = styles.Style(name="X", path=None, edges={"raised": {"border": "darker(border_strong, 0.5)"}})
        p = palette.derive("#FA8562", "#F5F5F5", "#303030")
        t = styles.widget_tokens(st, p, 50)
        self.assertEqual(t["w.button.border"], palette.darker(p["border_strong"], 0.5))

    def test_cli_check_style(self):
        self.assertEqual(cli.main(["check-style", str(DEFAULT_STYLE)]), 0)


class TokenTests(unittest.TestCase):
    def setUp(self):
        self.style = styles.load(DEFAULT_STYLE)

    def test_build_defaults(self):
        t = tokens.build(defaults(), self.style)
        self.assertEqual(t["accent"], settings.DEFAULTS["global"]["accent"])
        self.assertEqual(t["accent_rgb"], palette.rgb_triplet(settings.DEFAULTS["global"]["accent"]))
        self.assertEqual(t["is_dark"], "false")
        self.assertEqual(t["panel.accent"], t["accent"])  # panel follows Global
        self.assertEqual(t["wb.title_bottom"], t["header"])  # title bar ends on toolbar color
        self.assertEqual(t["term.bg"], t["base"])
        self.assertEqual(t["tooltip.bg"], t["menu_bg"])
        self.assertEqual(t["switch.r"], "11")  # fully round by default (22px tall)
        self.assertEqual(t["w.menu_item.hover_fg"], t["text"])
        self.assertTrue(all(isinstance(v, str) for v in t.values()))

    def test_separate_panel_colors(self):
        s = settings.apply_preset(defaults(), json.loads(
            (REPO / "presets/panel/coral-night-panel.json").read_text()))
        t = tokens.build(s, self.style)
        self.assertEqual(t["panel.bg"], "#2B2B2B")
        self.assertEqual(t["menu.bg"], "#2B2B2B")
        self.assertEqual(t["bg"], "#F5F5F5")

    def test_panel_and_menu_shapes(self):
        s = defaults()
        s["panel"]["panel_shape"] = {"follow_global": False, "roundness": 100, "gradient": 0}
        s["panel"]["menu_shape"] = {"follow_global": False, "roundness": 0, "gradient": 0}
        t = tokens.build(s, self.style, panel_height=40)
        self.assertEqual(t["panel.r"], "20")
        self.assertEqual(t["menu.r"], "0")
        self.assertEqual(t["panel.pb_rest_top"], t["panel.pb_rest_bottom"])

    def test_opacity(self):
        t = tokens.build(defaults(), self.style)
        self.assertEqual((t["panel.opacity"], t["menu.opacity"]), ("0.7", "0.94"))
        s = defaults()
        s["panel"]["menu_opacity"] = 60
        self.assertTrue(any("see-through" in n for n in tokens.warnings(s)))
        with self.assertRaises(settings.SettingsError):
            settings.from_dict({"panel": {"panel_opacity": 10}})

    def test_old_marker_names_are_rejected(self):
        d = Path(tempfile.mkdtemp())
        (d / "style.toml").write_text('name = "T"\n[widgets]\ntab = { active_marker = "accent_top" }\n')
        with self.assertRaises(styles.StyleError):
            styles.load(d)

    def test_spin_gap(self):
        # xl_cheese: raised buttons beside a recessed field look better apart
        s = defaults()
        for name, gap in (("xl-Cheeselooks", 5), ("xl-Cheeselooks-Dark", 5), ("Claude", 5),
                          ("Claude-Dark", 5), ("xl-Vintage", 5), ("xl-Classic", 0), ("xl-Gummy", 0)):
            st = styles.find(name, [REPO / "styles"])
            self.assertEqual(st.spin_gap, gap, name)
            t = tokens.build(s, st)
            for key, field in (("spin.css", "entry"), ("spin4.css", "text")):
                if gap:
                    self.assertIn(f"> {field}, ", t[key], name)
                    self.assertIn(f"margin-right: {gap}px", t[key], name)
                    self.assertIn(f"{spin.STRONG} > button + button {{", t[key], name)   # the + keeps its shadow
                else:      # joined: only the disabled button, solid so the field can't show through
                    self.assertNotIn("margin-right", t[key], name)
                    self.assertIn("button:disabled", t[key], name)
        self.assertIn("{{spin.css}}", (REPO / "templates" / "gtk-3.0" / "xl.css.tmpl").read_text())
        self.assertIn("{{spin4.css}}", (REPO / "templates" / "gtk-4.0" / "xl.css.tmpl").read_text())
        for bad in ("5", -1, 13, True):
            errors, _w = styles.check({"name": "T", "spin_gap": bad})
            self.assertTrue(any("spin_gap" in e for e in errors), bad)

    def test_tab_kinds_and_markers(self):
        s = defaults()
        css = tokens.build(s, self.style)["tabs.css"]
        self.assertIn("tabs: boxed, selected marker: none", css)
        for kind, marker, expect, bottom in (("open", "line", "inset 0 2px 0", "inset 0 -2px 0"),
                                             ("pills", "glow", "8px -8px", "inset 0 -1px 0 #"),
                                             ("boxed", "line", "inset 0 2px 0", "inset 0 -2px 0")):
            st = styles.Style(name="T", path=None, widgets={"tab": {"tab_kind": kind, "active_marker": marker}})
            css = tokens.build(s, st)["tabs.css"]
            self.assertIn(expect, css, (kind, marker))
            self.assertIn(bottom, css)          # bottom tabs get the marker on their bottom edge
        self.assertIn("border-bottom-style: solid", tokens.build(s, self.style)["tabs.css"])  # boxed: edge facing the page
        st = styles.Style(name="T", path=None, widgets={"tab": {"tab_kind": "pills", "active_marker": "glow"}})
        t = tokens.build(s, st)
        self.assertIn(f"padding: 3px;\n  background-color: {t['header']}", t["tabs.css"])  # trough = toolbar color
        # a whole pill in the accent, its text the theme's text-on-accent
        st = styles.Style(name="T", path=None,
                          widgets={"tab": {"tab_kind": "pills", "selected_color": "accent"}})
        t = tokens.build(s, st)
        checked = t["tabs.css"].split("tab:checked {")[1]
        self.assertIn(f"background-color: {t['accent']}", checked)
        self.assertIn(f"color: {t['accent_fg']}", checked)
        self.assertIn(f"background-color: {t['accent']}", tabs.adw_css(t))      # libadwaita's tab bar too
        self.assertIn("inset 0 1px 0", t["tabs.css"])      # glow edge line is 1px

    def test_layout_and_accent_name(self):
        s = defaults()
        s["window_borders"]["button_layout"] = "left"
        t = tokens.build(s, self.style)
        self.assertEqual(t["wb.button_layout"], "close,minimize,maximize:")
        self.assertEqual(t["adw.accent_name"], "orange")
        self.assertEqual(tokens.nearest_adw_accent("#3584E4"), "blue")
        self.assertEqual(tokens.nearest_adw_accent("#808080"), "slate")

    def test_title_bar_follows_the_style(self):
        # xl-Classic's blue title bar comes from the accent (xl_cheese): the
        # theme leaves it on Follow theme, the style works it out
        for name in ("xl-Classic", "xl-Classic Dark"):
            data = themes.load(name)
            self.assertIsNone(data["window_borders"]["title_bar"])
            style, _ = cli.style_or_stand_in(data)
            t = tokens.build(data, style)
            self.assertLess(palette.contrast(t["wb.title"], "#5178B2"), 1.05)   # as it was fixed
            self.assertEqual((t["wb.text"], t["wb.border"]), ("#FFFFFF", t["wb.title"]))
            data["global"]["accent"] = "#E8D44D"                       # a yellow accent: a yellow bar,
            t = tokens.build(data, style)
            self.assertNotEqual(t["wb.text"], "#FFFFFF")                # dark text that reads on it
            self.assertGreater(palette.contrast(t["wb.title"], t["wb.text"]), 4.5)
            data["window_borders"].update(separate_colors=True, title_bar="#336633")
            self.assertEqual(tokens.build(data, style)["wb.title"], "#336633")      # yours wins
        # fixed colours aren't allowed: they wouldn't follow the color choosers
        errors, _ = styles.check({"name": "x", "title_bar": {"color": "#123456"}})
        self.assertTrue(any("title_bar.color" in e for e in errors))
        errors, _ = styles.check({"name": "x", "title_bar": {"color": "accent",
                                                             "border": "darker(title_bar, 0.1)"}})
        self.assertEqual(errors, [])


    def test_xfwm4_theme(self):
        # XFCE's window borders: an xfwm4 theme, every picture an SVG worked
        # out from the same tokens as the GTK and Muffin title bars
        data = themes.load("xl-Classic")
        style, _ = cli.style_or_stand_in(data)
        t = tokens.build(data, style)
        self.assertIn("file:xfwm4/themerc", t)
        rc = t["file:xfwm4/themerc"]
        self.assertIn(f"active_text_color={t['wb.text']}", rc)
        self.assertIn(f"inactive_text_color={t['wb.unfocused_text']}", rc)
        f = xfwm.files(t)
        for s in ("active", "inactive"):
            for n in range(1, 6):
                self.assertIn(f"title-{n}-{s}", f)
            for part in ("top-left", "top-right"):
                self.assertIn(f"{part}-{s}", f)
            for b in xfwm.BUTTONS:
                for st in ("active", "inactive", "prelight", "pressed"):
                    self.assertIn(f"{b}-{st}", f)
                    self.assertIn(f"{b}-toggled-{st}", f)
        # title bar height = title-3's height; the gradient's colours are in it
        bar = f["title-3-active"]
        self.assertIn(f'height="{t["wb.height"]}"', bar)
        self.assertIn("linearGradient", bar)
        self.assertIn("linearGradient", f["title-3-inactive"])      # unfocused: faded, not flat
        # sides only with a border; without one xfwm4 draws none
        data["window_borders"]["border_width"] = 4
        f = xfwm.files(tokens.build(data, style))
        self.assertIn('width="4"', f["left-active"])
        self.assertIn("bottom-right-inactive", f)
        data["window_borders"]["border_width"] = 0
        f = xfwm.files(tokens.build(data, style))
        self.assertFalse(any(k.startswith(("left", "right", "bottom")) for k in f))
        # roundness: the corners are as wide as the radius, the outline curves
        data["window_borders"]["window_roundness"] = 100
        t = tokens.build(data, style)
        f = xfwm.files(t)
        self.assertIn(f'width="{t["wb.r"]}"', f["top-left-active"])
        self.assertNotIn('<rect x="0" y="0" ', f["top-left-active"])     # the top row starts inside the curve
        for k, v in f.items():
            if k != "themerc":
                self.assertTrue(v.lstrip().startswith("<svg"), k)
        # xfwm4 keeps only fully opaque pixels: the corner is whole pixels,
        # and the border runs unbroken round the curve (xl_cheese)
        rnd = xfwm._Round(14, 1)
        for y in range(14):
            row = [rnd.pixel(x, y) for x in range(14)]
            first = next(x for x, (inside, _w) in enumerate(row) if inside)
            self.assertEqual(row[first][1], 1.0)            # the outermost pixel is border
        self.assertIn('shape-rendering="crispEdges"', f["top-left-active"])
        # Button spacing: the style's gap and yours, as GTK has
        data = themes.load("xl-Classic")
        data["window_borders"]["button_spacing"] = 10
        self.assertIn("button_spacing=10", xfwm.themerc(tokens.build(data, style)))
        # maximized, as Muffin and Marco: no top border, buttons as far from the edge
        data["window_borders"]["border_width"] = 3
        rc = xfwm.themerc(tokens.build(data, style))
        self.assertIn("frame_border_top=3", rc)
        offset = rc.split("button_offset=")[1].split()[0]
        self.assertIn(f"maximized_offset={offset}", rc)
        # gargantuan: the close button in the corner leaves the corner see-through,
        # its glyph on whole pixels; drawn faces keep their highlight and shade
        data = themes.load("xl-Pigeon")
        style, _ = cli.style_or_stand_in(data)
        f = xfwm.files(tokens.build(data, style))
        self.assertIn('clipPath id="cut"', f["close-active"])
        self.assertNotIn('clipPath id="cut"', f["maximize-active"])
        self.assertIn('<svg x="11" y="7"', f["close-active"])
        data = themes.load("xl-Gummy")
        style, _ = cli.style_or_stand_in(data)
        f = xfwm.files(tokens.build(data, style))
        self.assertIn('fill-rule="evenodd"', f["hide-active"])          # an inset layer
        # Linked: each side of xfwm4's layout is one group (shade joins it),
        # and a join has no right border, so the inner layers reach the edge
        t = tokens.build(data | {"window_borders": data["window_borders"] | {"button_style": "linked"}}, style)
        self.assertEqual(xfwm._joins(t), {"hide": "first", "maximize": "middle", "close": "last"})
        self.assertEqual(t["xfwm.button_layout"], "|HMC")                 # the buttons GTK shows
        left = data["window_borders"] | {"button_style": "linked", "button_layout": "left"}
        self.assertEqual(tokens.build(data | {"window_borders": left}, style)["xfwm.button_layout"], "CHM|")
        face = titlebuttons.Face("rect", "#DDDDDD", "#CCCCCC", "#222222", 4)
        svg, _pad = titlebuttons.shadowed_face_svg(face, 30, 24, "inset -2px 0 0 #000000", joined="first")
        self.assertIn('width="29"', svg.split('<clipPath id="in">')[1])        # 30 - 2 borders + the open side

    def test_unfocused_title_gradient(self):
        # unfocused title bars keep their gradient, faded by Unfocused depth,
        # and still end on the toolbar / menu bar colour (xl_cheese)
        data = themes.load("xl-Classic")
        data["window_borders"]["title_gradient"] = 40
        style, _ = cli.style_or_stand_in(data)

        def stops(t, key):
            return [c for _o, c in (x.split(":", 1) for x in t[key].split())]
        t = tokens.build(data, style)
        focused, unfocused = stops(t, "wb.title_stops"), stops(t, "wb.unfocused_stops")
        self.assertEqual(unfocused[-1], t["wb.unfocused"])                # the seam is kept
        self.assertEqual(focused[-1], unfocused[-1])
        self.assertLess(palette.contrast(unfocused[0], unfocused[-1]),
                        palette.contrast(focused[0], focused[-1]))       # weaker
        self.assertGreater(palette.contrast(unfocused[0], unfocused[-1]), 1.01)
        self.assertIn("<gradient", t["wb.ops.titlebar_unfocused"])        # Muffin and Marco
        self.assertNotEqual(t["wb.unfocused_grad"], f"image({t['wb.unfocused']})")   # GTK
        for depth, same in ((0, False), (100, True)):
            data["style"]["unfocused_depth"] = depth
            t = tokens.build(data, style)
            if same:
                self.assertEqual(t["wb.unfocused_stops"], t["wb.title_stops"])
            else:
                self.assertEqual(t["wb.unfocused_grad"], f"image({t['wb.unfocused']})")   # flat, as before

    def test_built_in_panels_keep_their_own_shape(self):
        # every built-in style gives the panel its own roundness and gradient,
        # and its menus their own roundness, so Global's sliders don't move
        # them (xl_cheese: xl-Gummy and xl-Classic followed Global,
        # xl-Cheeselooks didn't)
        styles_dir = Path(__file__).resolve().parent.parent / "styles"
        for d in sorted(styles_dir.iterdir()):
            text = (d / "style.toml").read_text(encoding="utf-8")
            defaults = text.split("[defaults]", 1)[1].split("\n[", 1)[0]
            for key in ("panel_roundness", "panel_gradient", "menu_roundness", "menu_item_roundness"):
                self.assertRegex(defaults, rf"(?m)^{key}\s*=", f"{d.name}: {key}")
        for name, _path, builtin in themes.list_themes():
            if builtin:
                panel = themes.load(name)["panel"]
                self.assertFalse(panel["panel_shape"]["follow_global"], name)
                self.assertFalse(panel["menu_shape"]["follow_global"], name)

    def test_menu_hover_grows_as_the_menu_turns_see_through(self):
        # from 99% down (xl_cheese)
        self.assertEqual(tokens.menu_hover_boost(100), 1)
        self.assertEqual(tokens.menu_hover_boost(99), 1)
        self.assertGreater(tokens.menu_hover_boost(98), 1)
        self.assertAlmostEqual(tokens.menu_hover_boost(30), 2.8)
        data = themes.load("xl-Cheeselooks")
        style, _ = cli.style_or_stand_in(data)
        data["panel"]["menu_opacity"] = 100
        t100 = tokens.build(data, style)
        data["panel"]["menu_opacity"] = 40
        t40 = tokens.build(data, style)
        bg = t100["menu.menu_bg"]
        self.assertGreater(palette.contrast(bg, t40["menu.main_hover"]),
                           palette.contrast(bg, t100["menu.main_hover"]) + 0.2)
        self.assertEqual(tokens._stretch("rgba(0, 0, 1, 0.15)", "#FFFFFF", 2), "rgba(0, 0, 1, 0.3)")
        # but never so far that the hover crowds its text (xl_cheese: at 30%
        # Minted's went dark under its text)
        for name in ("Minted", "xl-Classic Dark", "xl-Cakewalk Dark"):
            data = themes.load(name)
            style, _ = cli.style_or_stand_in(data)
            data["panel"]["menu_opacity"] = 30
            t = tokens.build(data, style)
            hover = tokens._flat(t["menu.main_hover"], t["menu.menu_bg"])
            self.assertGreaterEqual(palette.contrast(hover, t["menu.main_hover_fg"]), 7, name)

    def test_title_bar_bottom_line(self):
        # [title_bar] bottom_line: where a glass title bar meets the menu bar
        # (xl_cheese); drawn by Marco, Muffin, xfwm4 and on header bars
        from cheeselooks import xfwm
        errors, warns = styles.check({"name": "N", "title_bar": {"bottom_line": "darker(title_bar, 0.25)"}})
        self.assertEqual((errors, warns), ([], []))
        self.assertTrue(styles.check({"name": "N", "title_bar": {"bottom_line": "#000000"}})[0])
        data = themes.load("xl-Gummy")
        style, _ = cli.style_or_stand_in(data)
        plain = tokens.build(data, style)
        self.assertEqual(plain["wb.bottom_line"], "")
        self.assertNotIn('y="height-1"', plain["wb.ops.titlebar_focused"])
        style.title_bar["bottom_line"] = "darker(title_bar, 0.25)"
        t = tokens.build(data, style)
        line = palette.darker(t["wb.title"], 0.25)
        self.assertEqual(t["wb.bottom_line"], line)
        self.assertEqual(t["wb.line"], line)                                  # header bars
        self.assertIn(f'<rectangle color="{line}" x="0" y="height-1"', t["wb.ops.titlebar_focused"])   # Marco
        self.assertIn(f"inset 0 -1px {line}", t["wb.ssd_title_focused"])                               # Muffin
        unf = t["wb.bottom_line_unfocused"]
        self.assertNotEqual(unf, line)                                         # faded when unfocused
        self.assertIn(f"inset 0 -1px {unf}", t["wb.ssd_title_unfocused"])
        h = int(t["wb.height"])
        self.assertIn(f'y="{h - 1}" width="10" height="1" fill="{line}"', xfwm._Bar(t, True).band(0, 10))    # xfwm4
        self.assertEqual(t["wb.line_unfocused"], unf)                           # header bars, backdrop

    def test_marco_window_borders(self):
        # MATE's Marco (xl_cheese): the corner's border on Marco's own 1-bit
        # mask, the faces' recess and drop shadow, and Button spacing
        from cheeselooks import metacity
        self.assertEqual(metacity.marco_cut(10, 10), 0)
        self.assertGreater(metacity.marco_cut(10, 0), metacity.marco_cut(10, 5))
        ops = metacity.border_ops("#112233", 1, 10)
        self.assertNotIn("<arc", ops)
        for y in range(10):           # the first pixel Marco keeps on each row is border
            x = metacity.marco_cut(10, y)
            self.assertIn(f'<rectangle color="#112233" x="{x}" y="{y}" width="', ops)
        self.assertIn(f'<rectangle color="#112233" x="width-', ops)          # the right corner too
        data = themes.load("xl-Bottoms Up")
        style, _ = cli.style_or_stand_in(data)
        t = tokens.build(data, style)
        st = t["wb.button_style"]
        g = titlebuttons.geometry(st, t)
        lay = titlebuttons.metacity_layout(st, t)
        # the box grows into the gap by as much as the gap shrinks: nothing moves
        self.assertGreater(lay["w"], g.w)
        self.assertEqual(lay["w"] + lay["gap_left"] + lay["gap_right"],
                         g.w + g.gap + titlebuttons.spacing(st, t))
        self.assertEqual(lay["h"] + lay["pad_top"] + lay["pad_bottom"], g.h + g.pad_top + g.pad_bottom)
        faces = [v for k, v in t.items() if k.startswith("file:metacity-1/tb-face-rect")]
        self.assertTrue(any("<filter" in v for v in faces))        # the drop shadow, blurred
        data["window_borders"]["button_spacing"] = 10
        t10 = tokens.build(data, style)
        lay10 = titlebuttons.metacity_layout(st, t10)
        self.assertEqual(lay10["w"] + lay10["gap_left"] + lay10["gap_right"], g.w + g.gap + 10)

    def test_mate_menus_follow_global(self):
        # MATE hides Menu style (Mint's menu there can't be rounded, and its
        # hovers look like buttons): menus follow Global's roundness (xl_cheese)
        data = themes.load("xl-Classic")
        style, _ = cli.style_or_stand_in(data)
        data["global"]["roundness"] = 60
        own = tokens.build(data, style)
        old = tokens.DESKTOP
        try:
            tokens.DESKTOP = desktop.MATE
            mate = tokens.build(data, style)
        finally:
            tokens.DESKTOP = old
        data["panel"]["menu_shape"]["follow_global"] = True
        follow = tokens.build(data, style)
        for key in ("menu.r", "menu.r2", "menu.item_r"):
            self.assertEqual(mate[key], follow[key], key)
        self.assertNotEqual(own["menu.r2"], mate["menu.r2"])

    def test_whisker_app_list_on_the_view_colour(self):
        # Xfce's Whisker menu: the app list on the view colour, as Mint-Y's,
        # at Menu opacity; the categories keep the menu's (xl_cheese)
        data = themes.load("Minted")
        style, _ = cli.style_or_stand_in(data)
        t = tokens.build(data, style)
        css = t["xfce_panel.css"]
        self.assertIn(f".launchers-pane {{\n  background-color: rgba({t['menu.base_rgb']}, 0.94); }}", css)
        self.assertNotIn(".launchers-pane, ", css)

    def test_follow_theme_border_uses_your_title_bar(self):
        # xl-Classic's border follows the title bar: one you pick takes the
        # border with it, and the Window Borders swatch says so (xl_cheese)
        data = themes.load("xl-Classic")
        style, _ = cli.style_or_stand_in(data)
        theme = tokens._derive(style, data["global"]["accent"], data["global"]["bg"], data["global"]["text"], 1.0)
        wb = {**data["window_borders"], "separate_colors": True, "title_bar": "#C92E2E", "border": None}
        self.assertEqual(tokens.title_colors(wb, style, theme)[2], "#C92E2E")

    def test_built_in_themes_follow_their_colors(self):
        # title bars and focus rings come from each style, worked out from the
        # theme's colors, not fixed in the theme (xl_cheese)
        for name, path, builtin in themes.list_themes():
            if not builtin:
                continue
            data = json.loads(path.read_text())["settings"]
            wb = data.get("window_borders", {})
            self.assertFalse({"title_bar", "title_text", "border"} & set(wb), name)
            self.assertNotIn("color", data.get("details", {}).get("focus_ring", {}), name)
        data = themes.load("xl-Organ Harvest")
        self.assertEqual(data["style"]["name"], "xl-Organ-Harvest")
        style, missing = cli.style_or_stand_in(data)
        self.assertEqual((style.name, missing), ("xl-Organ-Harvest", ""))
        t = tokens.build(data, style)
        for got, was in ((t["wb.title"], "#D6CE7D"), (t["wb.text"], "#08686F"), (t["wb.border"], "#A4CA64")):
            self.assertLess(palette.contrast(got, was), 1.05)

    def test_focus_ring_follows_the_style(self):
        data = themes.load("xl-Bottoms Up")
        style, _ = cli.style_or_stand_in(data)
        self.assertEqual(tokens.build(data, style)["focus.ring"], palette.rgba(data["global"]["accent"], 1.0))
        data["global"]["accent"] = "#3366CC"                       # follows the accent
        self.assertEqual(tokens.build(data, style)["focus.ring"], palette.rgba("#3366CC", 1.0))
        data["details"]["focus_ring"]["color"] = "#00FF00"         # yours wins
        self.assertEqual(tokens.build(data, style)["focus.ring"], palette.rgba("#00FF00", 1.0))
        plain = styles.load(REPO / "styles" / "Claude")             # no rule: text at 25%
        self.assertEqual(plain.focus_ring, {})
        t = tokens.build(defaults(), plain)
        self.assertEqual(t["focus.ring"], palette.rgba(t["text"], 0.25))
        errors, _ = styles.check({"name": "x", "focus_ring": {"color": "#123456"}})
        self.assertTrue(any("focus_ring.color" in e for e in errors))


class RenderAndInstallTests(unittest.TestCase):
    def test_unknown_token_is_an_error(self):
        with self.assertRaises(render.TemplateError) as ctx:
            render.render_text("a {{accent}}\nb {{nope}}", {"accent": "#000000"}, "x.css")
        self.assertIn("x.css:2", ctx.exception.problems[0])

    def test_window_borders_xml(self):
        import xml.dom.minidom
        st = styles.load(DEFAULT_STYLE)
        for width in (0, 1, 6):
            s = defaults()
            s["window_borders"]["border_width"] = width
            with tempfile.TemporaryDirectory() as tmp:
                theme = Path(tmp) / "xl-Cheeselooks"
                install.install(REPO / "templates", tokens.build(s, st), theme, Path(tmp) / "good")
                meta = theme / "metacity-1"
                text = (meta / "metacity-theme-3.xml").read_text()
                doc = xml.dom.minidom.parseString(text)          # well-formed
                border = [d for d in doc.getElementsByTagName("draw_ops")
                          if d.getAttribute("name") == "border_focused"][0]
                drawn = border.getElementsByTagName("rectangle") + border.getElementsByTagName("arc")
                self.assertEqual(bool(drawn), width > 0, width)   # nothing at all at width 0
                # Metacity/Muffin reject newer features without version guards
                for title in doc.getElementsByTagName("title"):
                    if title.hasAttribute("ellipsize_width"):
                        self.assertEqual(title.getAttribute("version"), ">= 3.1")
                for name in ("close-icon.svg", "max-icon.svg"):
                    self.assertTrue((meta / name).exists(), name)
                # every image a draw op names is in the theme
                for img in doc.getElementsByTagName("image"):
                    self.assertTrue((meta / img.getAttribute("filename")).exists(), img.getAttribute("filename"))
                self.assertNotIn("{{", text)

    def test_title_button_styles(self):
        import xml.dom.minidom
        from cheeselooks import titlebuttons
        st = styles.load(DEFAULT_STYLE)
        for name in titlebuttons.STYLES:
            for layout in ("right", "left"):
                s = defaults()
                s["window_borders"]["button_style"] = name
                s["window_borders"]["button_layout"] = layout
                with tempfile.TemporaryDirectory() as tmp:
                    theme = Path(tmp) / "xl-Cheeselooks"
                    install.install(REPO / "templates", tokens.build(s, st), theme, Path(tmp) / "good")
                    meta = theme / "metacity-1"
                    doc = xml.dom.minidom.parseString((meta / "metacity-theme-3.xml").read_text())
                    for img in doc.getElementsByTagName("image"):
                        f = meta / img.getAttribute("filename")
                        self.assertTrue(f.exists(), (name, f.name))
                        if f.name.startswith("tb-"):
                            xml.dom.minidom.parseString(f.read_text())     # well-formed SVG
                    for css in ("gtk-3.0/xl.css", "gtk-4.0/xl.css"):
                        text = (theme / css).read_text()
                        self.assertIn(f"Title buttons: {titlebuttons.STYLES[name]}", text)
                    import re as _re
                    for folder in ("gtk-3.0", "gtk-4.0", "libadwaita-1.5"):
                        for css in (theme / folder).glob("*.css"):
                            for url in _re.findall(r'url\("(assets/tb-[^"]+)"\)', css.read_text()):
                                self.assertTrue((theme / folder / url).exists(), (name, folder, url))

    def test_gtk3_combobox_appears_as_list(self):
        # GTK 3's pop-up combo menu closes at once when the mouse moves while clicking
        st = styles.load(DEFAULT_STYLE)
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp) / "xl-Cheeselooks"
            install.install(REPO / "templates", tokens.build(defaults(), st), theme, Path(tmp) / "good")
            text = (theme / "gtk-3.0" / "xl.css").read_text()
            self.assertIn("combobox,\n.linked > combobox > box > button.combo {\n  -GtkComboBox-appears-as-list: 1; }", text)
            self.assertNotIn("appears-as-list", (theme / "gtk-4.0" / "xl.css").read_text())

    def test_path_bar_arrow_keeps_its_button_when_disabled(self):
        # Nemo keeps its greyed-out ▶ at the end of the path; drawn flat, the row
        # seemed to lose its right end (xl_cheese, 3 Dec 2026)
        st = styles.load(DEFAULT_STYLE)
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp) / "t"
            install.install(REPO / "templates", tokens.build(defaults(), st), theme, Path(tmp) / "good")
            css = (theme / "gtk-3.0" / "xl.css").read_text()
            flat = css[css.index("headerbar button:disabled:not(:checked)"):]
            flat = flat[:flat.index("{")]
            for sel in flat.split(","):
                self.assertIn(":not(.slider-button)", sel, sel)

    def test_glyph_sets(self):
        import re as _re
        import xml.dom.minidom
        from cheeselooks import titlebuttons
        st = styles.load(DEFAULT_STYLE)
        for style in ("drawn", "dots", "gargantuan", "classic"):
            for glyphs in list(titlebuttons.GLYPH_SET_NAMES) + [None]:
                s = defaults()
                s["window_borders"].update(button_style=style, button_glyphs=glyphs)
                with tempfile.TemporaryDirectory() as tmp:
                    theme = Path(tmp) / "xl-Cheeselooks"
                    install.install(REPO / "templates", tokens.build(s, st), theme, Path(tmp) / "good")
                    meta = theme / "metacity-1"
                    doc = xml.dom.minidom.parseString((meta / "metacity-theme-3.xml").read_text())
                    for img in doc.getElementsByTagName("image"):
                        self.assertTrue((meta / img.getAttribute("filename")).exists(), (style, glyphs))
                    css = (theme / "gtk-3.0" / "xl.css").read_text()
                    for url in _re.findall(r'url\("(assets/tb-[^"]+)"\)', css):
                        self.assertTrue((theme / "gtk-3.0" / url).exists(), (style, glyphs, url))
        self.assertEqual(titlebuttons.glyph_set("dots", None), "marks")       # the style's own
        self.assertEqual(titlebuttons.glyph_set("dots", "thin"), "thin")      # yours wins
        s = defaults()
        s["window_borders"]["button_style"] = "arrows"                        # renamed
        self.assertEqual(settings.from_dict(s)["window_borders"]["button_style"], "unpretentious")

    def test_gargantuan_reaches_the_top(self):
        """Gargantuan buttons fill a GTK 4 header bar: libadwaita's padding
        above and below them is taken out (it left a strip over them)."""
        rule = "headerbar, headerbar > windowhandle > box { padding-top: 0; padding-bottom: 0; }"
        for style, expect in (("gargantuan", True), ("dots", False)):
            s = defaults()
            s["window_borders"]["button_style"] = style
            t = tokens.build(s, styles.load(DEFAULT_STYLE))
            self.assertEqual(rule in t["titlebuttons4.css"], expect, style)

    def test_boing_grows_its_glyphs(self):
        """Boing: nothing drawn in any state; the glyph (Corners by default) is
        drawn larger on hover, in apps and on the window borders."""
        from cheeselooks import titlebuttons
        s = defaults()
        s["window_borders"].update(button_style="boing", button_glyphs=None)
        t = tokens.build(s, styles.load(DEFAULT_STYLE))
        fc = titlebuttons.faces("boing", t)
        self.assertTrue(all(f.shape == "none" for f in fc.values()))
        self.assertEqual(fc[("close", "hover")].grow, titlebuttons.BOING_HOVER)
        self.assertEqual(fc[("close", "rest")].grow, 1.0)
        css, files = titlebuttons.css("boing", t, gtk4=True)
        self.assertIn("tb-corner-close-g123-", css)
        self.assertIn('scale(1.23)', files[next(f for f in files if "corner-close-g123" in f)])
        tok, _files = titlebuttons.metacity("boing", t)
        self.assertIn("corner-close-g123", tok["wb.ops.close_prelight"])
        self.assertNotIn("-g1", tok["wb.ops.close_focused"])

    def test_inverted_gradient(self):
        """inverted (xl_cheese's panel bar, lit from below): a bright top edge,
        a dip to the bottom colour, a climb back to the top colour and a dark
        bottom edge; inverted_edge sets the depth, glow and shade the edges."""
        stops = palette.gradient_stops("#EEEEEE", "#BBBBBB", "inverted", edge=0.15, glow=0.6, shade=0.35)
        self.assertEqual([o for o, _c in stops], [0.0, 0.15, 0.85, 1.0])
        self.assertEqual(stops[1][1], "#BBBBBB")
        self.assertEqual(stops[2][1], "#EEEEEE")
        self.assertGreater(palette.luminance(stops[0][1]), palette.luminance("#EEEEEE"))
        self.assertLess(palette.luminance(stops[3][1]), palette.luminance("#BBBBBB"))
        # in a style sheet, buttons and the title bar
        d = Path(tempfile.mkdtemp())
        (d / "style.toml").write_text('name = "Inv"\ngradient_shape = "inverted"\ninverted_edge = 0.15\n'
                                      '[title_bar]\ngradient_shape = "inverted"\n')
        st = styles.load(d)
        self.assertEqual(st.inverted_edge, 0.15)
        t = tokens.build(defaults(), st)
        self.assertIn(" 15%", t["button_grad"])
        # tabs sit on their page: no dark bottom edge, the climb ends on the tab's own colour
        self.assertTrue(t["w.tab.hover_grad"].endswith(f"{t['w.tab.hover_bottom']})"))
        self.assertEqual(t["w.tab.hover_grad"].count("%"), 1)
        self.assertIn("(height-1)*10/100", t["wb.ops.titlebar_focused"])  # the glow ends at 10% (below the 1px border), then one climb
        self.assertEqual(t["wb.ops.titlebar_focused"].count("<gradient"), 2)
        # checked like glass's settings
        errs, warns = styles.check({"name": "X", "inverted_edge": 0.8})
        self.assertTrue(any("inverted_edge" in e for e in errs))
        errs, warns = styles.check({"name": "X", "inverted_glow": 0.5})
        self.assertTrue(any("only matters" in w for w in warns))

    def test_inverted_panel_and_title_bar(self):
        """[panel] inverted, approximated for Cinnamon: the gradient turned
        over, a soft glow from the top edge, a 1px bottom line; side panels
        stay smooth. [title_bar] inverted ends on the toolbar colour."""
        d = Path(tempfile.mkdtemp())
        (d / "style.toml").write_text('name = "Inv"\n[panel]\ngradient_shape = "inverted"\n'
                                      'inverted_edge = 0.15\n[title_bar]\ngradient_shape = "inverted"\n')
        self.assertEqual(styles.check({"name": "Inv", "panel": {"gradient_shape": "inverted"}}), ([], []))
        s = defaults()
        s["window_borders"]["title_gradient"] = 30
        t = tokens.build(s, styles.load(d))
        css = t["panel_shape.css"]
        self.assertIn(f"background-gradient-start: rgba({palette.rgb_triplet(t['panel.panel_bottom'])}", css)
        self.assertIn(f"background-gradient-end: rgba({palette.rgb_triplet(t['panel.panel_top'])}", css)
        self.assertIn("border-bottom: 1px solid", css)
        self.assertIn("box-shadow: inset 0 ", css)
        self.assertNotIn("panel-left", css)
        # the settings app's drawn panel gets the same pieces
        self.assertEqual((t["panel.bar_top"], t["panel.bar_bottom"]), (t["panel.panel_bottom"], t["panel.panel_top"]))
        self.assertTrue(t["panel.bar_shadow"].startswith("inset 0 "))
        self.assertTrue(t["panel.pb_glow"].startswith("inset 0 "))
        self.assertTrue(t["wb.title_grad"].endswith(f"{t['wb.title_bottom']})"))        # blends into the toolbar
        self.assertEqual(t["wb.title_grad"].count("%"), 1)                  # glow, dip, climb: one run
        self.assertEqual(t["wb.ops.titlebar_focused"].count("<gradient"), 2)
        plain = tokens.build(s, styles.Style(name="Fixture", path=None))
        self.assertEqual(plain["panel_shape.css"], "/* panel bar: smooth */")
        # panel buttons the same way: colours turned over, the glow as their shadow, a bottom line
        w = "panel.w.panel_button."
        self.assertEqual((t[w + "color_top"], t[w + "color_bottom"]), (plain[w + "color_bottom"], plain[w + "color_top"]))
        self.assertTrue(t[w + "st_shadow"].startswith("inset 0 ") and "-" in t[w + "st_shadow"])
        self.assertIn("border-bottom-color", t["panel_buttons_shape.css"])
        self.assertNotIn("border-bottom-color", plain["panel_buttons_shape.css"])
        errs, _w = styles.check({"name": "X", "panel": {"gradient_shape": "glass"}})
        self.assertTrue(errs)

    def test_inverted_main_menu_hovers(self):
        """[panel] menu_hover_shape = "inverted": the main menu's hovered items
        as the panel bar (turned over, a top glow, a bottom line); a hover
        edge keeps its line instead of the glow."""
        st = styles.Style(name="Fixture", path=None, panel={"menu_hover_shape": "inverted"})
        plain = tokens.build(defaults(), styles.Style(name="Fixture", path=None))
        t = tokens.build(defaults(), st)
        self.assertEqual((t["menu.main_hover_top"], t["menu.main_hover_bottom"]),
                         (plain["menu.main_hover_bottom"], plain["menu.main_hover_top"]))
        self.assertTrue(t["menu.main_hover_ring"].startswith("inset 0 "))
        self.assertIn("border-bottom-color", t["menu_hover_shape.css"])
        # the selected category and the favorites (both layouts) too
        for name in ("category", "fav_main_hover", "side_hover"):
            self.assertEqual((t[f"menu.{name}_top"], t[f"menu.{name}_bottom"]),
                             (plain[f"menu.{name}_bottom"], plain[f"menu.{name}_top"]), name)
        for sel in (".menu-category-button-selected", ".menu-favorites-button:hover", ".appmenu-sidebar-button:hover"):
            self.assertIn(sel, t["menu_hover_shape.css"])
        self.assertEqual(plain["menu_hover_shape.css"], "/* main menu hovers: smooth */")
        edged = tokens.build(defaults(), styles.Style(name="Fixture", path=None,
                             panel={"menu_hover_shape": "inverted", "menu_hover_edge": "focus"}))
        self.assertIn("1px", edged["menu.main_hover_ring"])                   # the line, not the glow
        self.assertEqual(styles.check({"name": "X", "panel": {"menu_hover_shape": "inverted"}}), ([], []))

    def test_spin(self):
        """spin(color, degrees): the hue turned, how light it looks kept (OKLCH),
        a full turn back where it started; usable in any style expression."""
        from cheeselooks.palette import _oklab
        acc = "#FA8562"
        self.assertEqual(palette.spin(acc, 0), acc)
        self.assertEqual(palette.spin(acc, 360), acc)
        self.assertEqual(palette.spin(acc, -90), palette.spin(acc, 270))
        opposite = palette.spin(acc, 180)
        self.assertNotEqual(opposite, acc)
        self.assertAlmostEqual(_oklab(opposite)[0], _oklab(acc)[0], places=2)
        for c in ("#3366CC", "#B0DA88", "#1F9EDE", "#FFFF00"):             # every hue, in gamut
            for d in range(0, 360, 15):
                self.assertTrue(palette.is_hex(palette.spin(c, d)))
        self.assertTrue(palette.is_hex(render.evaluate("mix(bg, spin(accent, 180), 0.2)",
                                                       palette.derive(acc, "#F5F5F5", "#303030"))))
        errs, _w = styles.check({"name": "X", "panel": {"menu_category": "spin(accent, 120)"}})
        self.assertEqual(errs, [])

    def test_saturate(self):
        """saturate(color, amount): toward the most vivid at the same hue and
        lightness (0-1), toward grey when negative; with spin and lighter,
        xl_cheese's teal #498588 becomes their coral #FF7969."""
        import math
        from cheeselooks.palette import _oklab
        teal = "#498588"
        chroma = lambda c: math.hypot(*_oklab(c)[1:])                      # noqa: E731
        self.assertEqual(palette.saturate(teal, 0), teal)
        self.assertGreater(chroma(palette.saturate(teal, 0.5)), chroma(teal))
        self.assertLess(chroma(palette.saturate(teal, -0.5)), chroma(teal))
        self.assertLess(chroma(palette.saturate(teal, -1)), 0.002)             # grey
        self.assertAlmostEqual(_oklab(palette.saturate(teal, 1))[0], _oklab(teal)[0], places=2)
        self.assertEqual(palette.saturate("#808080", 1), "#808080")            # no hue to strengthen
        coral = render.evaluate("saturate(lighter(spin(accent, 189), 0.35), 0.98)",
                                palette.derive(teal, "#F5F5F5", "#303030"))
        self.assertLess(math.dist(_oklab(coral), _oklab("#FF7969")), 0.01)
        errs, _w = styles.check({"name": "X", "panel": {"menu_category": "saturate(accent, 0.4)"}})
        self.assertEqual(errs, [])

    def test_text_on_worked_out_faces(self):
        """Text on a face a style works out: light on a vivid face that still
        reads (xl_cheese's coral from spin/saturate got dark text), the better
        contrast on greys and pale faces (white on a light grey doesn't read)."""
        self.assertEqual(palette.text_on("#FF7969", "#303030", "#FFFFFF"), "#FFFFFF")
        self.assertEqual(palette.text_on("#3366CC", "#303030", "#FFFFFF"), "#FFFFFF")
        self.assertEqual(palette.text_on("#C0BDBA", "#303030", "#FFFFFF"), "#303030")   # a light grey
        self.assertEqual(palette.text_on("#FFE9A8", "#303030", "#FFFFFF"), "#303030")   # pale
        st = styles.Style(name="Fixture", path=None,
                          panel={"menu_category": "saturate(lighter(spin(accent, 189), 0.35), 0.98)"})
        s = defaults()
        s["global"]["accent"] = "#498588"
        self.assertEqual(tokens.build(s, st)["menu.category_fg"], "#FFFFFF")

    def test_menu_backgrounds(self):
        """[panel] menu_bg for Cinnamon's menus (the favorites column and hover
        keep their step from it) and [palette] menu for apps' menus."""
        plain = tokens.build(defaults(), styles.Style(name="Fixture", path=None))
        st = styles.Style(name="Fixture", path=None, panel={"menu_bg": "#203040"}, palette={"menu": "#405060"})
        t = tokens.build(defaults(), st)
        self.assertEqual(t["menu.menu_bg"], "#203040")                       # Cinnamon menus
        self.assertEqual(t["menu_bg"], "#405060")                            # apps' menus
        step = [b - a for a, b in zip(palette.to_rgb(plain["menu.menu_bg"]), palette.to_rgb(plain["menu.fav_bg"]))]
        self.assertEqual([b - a for a, b in zip(palette.to_rgb(t["menu.menu_bg"]), palette.to_rgb(t["menu.fav_bg"]))], step)
        self.assertEqual(plain["menu_bg"], plain["base"])                    # default: as Mint-Y
        errs, _w = styles.check({"name": "X", "panel": {"menu_bg": "darker(bg, 0.05)"},
                                 "palette": {"menu": "lighter(base, 0.3)"}})
        self.assertEqual(errs, [])

    def test_debian_packaging_matches(self):
        """debian/ (the PPA's official build) stays in step with tools/build-deb.py
        and the version: same version, same dependencies, same file layout."""
        import importlib.util, re as _re
        import cheeselooks
        spec = importlib.util.spec_from_file_location("bd", REPO / "tools/build-deb.py")
        bd = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bd)
        top = (REPO / "debian/changelog").read_text().split("\n", 1)[0]
        self.assertEqual(_re.search(r"\(([^)]+)\)", top).group(1), cheeselooks.__version__)
        control = (REPO / "debian/control").read_text()
        for dep in (d.strip() for d in bd.DEPENDS.split(",")):
            self.assertIn(dep, control)
        self.assertIn("tools/build-deb.py --stage debian/theme-roller", (REPO / "debian/rules").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            bd.stage(Path(tmp), docs=False)
            self.assertTrue((Path(tmp) / "usr/bin/theme-roller").is_file())
            self.assertFalse((Path(tmp) / "usr/share/doc").exists())             # debhelper's job there

    def test_cinnamon_scrollbar_override(self):
        """Cinnamon's Themes settings can force a scrollbar width in your own
        gtk.css, over any theme: the Details tab names it (xl_cheese)."""
        from unittest import mock
        from cheeselooks import app
        d = Path(tempfile.mkdtemp())
        with mock.patch.object(app.GLib, "get_user_config_dir", return_value=str(d)):
            self.assertIsNone(app.cinnamon_scrollbar_width())                  # no file
            (d / "gtk-3.0").mkdir()
            css = d / "gtk-3.0" / "gtk.css"
            css.write_text("window { color: red; }\n")
            self.assertIsNone(app.cinnamon_scrollbar_width())                  # no override
            css.write_text("window { color: red; }\n"
                           "/***** scrollbar slider - cinnamon-settings-generated - do not edit *****/\n"
                           "scrollbar slider {\n  min-width: 10px;\n  min-height: 10px;\n}\n")
            self.assertEqual(app.cinnamon_scrollbar_width(), 10)
            css.write_text("/* scrollbar slider { min-width: 12px; } */\n")
            self.assertIsNone(app.cinnamon_scrollbar_width())                  # commented out

    def test_reopens_on_unapplied_custom(self):
        """Closed with Custom changes made after the last Apply: the app opens
        on them (xl_cheese); applied since, or the same as the desktop: not."""
        import os
        from unittest import mock
        from cheeselooks import app
        d = Path(tempfile.mkdtemp())
        applied_f, custom_f = d / "settings.json", d / "custom.json"
        applied = defaults()
        with mock.patch.object(paths, "settings_file", return_value=applied_f), \
                mock.patch.object(themes, "custom_file", return_value=custom_f):
            self.assertIsNone(app._unapplied_custom(applied))                 # no Custom yet
            applied_f.write_text(json.dumps(applied))
            changed = copy.deepcopy(applied)
            changed["global"]["accent"] = "#123456"
            themes.save_custom(changed, "xl-Cheeselooks")
            os.utime(applied_f, (1, 1))                                       # applied long before
            got = app._unapplied_custom(applied)
            self.assertEqual(got["global"]["accent"], "#123456")
            self.assertEqual(got["theme"], themes.CUSTOM)
            os.utime(applied_f, None); os.utime(custom_f, (1, 1))              # applied after
            self.assertIsNone(app._unapplied_custom(applied))
            themes.save_custom(applied, "xl-Cheeselooks")                     # nothing new
            os.utime(applied_f, (1, 1))
            self.assertIsNone(app._unapplied_custom(applied))

    def test_old_button_style_names(self):
        s = defaults()
        s["window_borders"]["button_style"] = "theme"
        self.assertEqual(settings.from_dict(s)["window_borders"]["button_style"], "flat")

    def test_libadwaita_block(self):
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        self.assertGreaterEqual(palette.contrast(t["adw.accent_text"], t["bg"]), 4.5)
        old_style = gtk4.block(REPO / "templates", t, css_variables=False)
        new_style = gtk4.block(REPO / "templates", t, css_variables=True)
        self.assertIn(f"@define-color accent_bg_color {t['accent']};", old_style)
        self.assertNotIn(":root", old_style)
        self.assertIn(f"--accent-bg-color: {t['accent']};", new_style)
        self.assertTrue(old_style.startswith(gtk4.BEGIN) and old_style.rstrip().endswith(gtk4.END))

    def test_libadwaita_theme_folder(self):
        # Mint's patched libadwaita reads <theme>/libadwaita-1.5/
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp) / "xl-Cheeselooks"
            t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
            install.install(REPO / "templates", t, theme, Path(tmp) / "good")
            adw = theme / "libadwaita-1.5"
            for name in ("base.css", "base-hc.css", "defaults-light.css", "defaults-dark.css"):
                self.assertTrue((adw / name).is_file(), name)
            light = (adw / "defaults-light.css").read_text()
            self.assertEqual(light, (adw / "defaults-dark.css").read_text())   # your colours either way
            self.assertIn(f"@define-color accent_bg_color {t['accent']};", light)
            base = (adw / "base.css").read_text()
            self.assertIn("xl-Cheeselooks for libadwaita", base)          # our layer is appended
            self.assertIn("windowcontrols > button:not(.osd):hover", base)  # our title buttons
            self.assertIn("toolbarview > .top-bar", base)                   # title gradient on headers
            self.assertIn("libadwaita tab bar", base)                       # AdwTabBar in the tab style
            self.assertIn("windowcontrols > button:hover > image", base)    # no circle behind icons
            self.assertNotIn("{{", base)
            self.assertNotIn("@mint_button_hover; border-radius: 100%", base)   # Mint's round ones gone
            self.assertFalse(list(adw.glob("*.part")))
            self.assertTrue((adw / "assets").is_dir())

    def test_gtk4_theme_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp) / "xl-Cheeselooks"
            t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
            install.install(REPO / "templates", t, theme, Path(tmp) / "good")
            g4 = theme / "gtk-4.0"
            for name in ("gtk.css", "gtk-dark.css", "base.css", "xl.css",
                         "assets/check-symbolic.svg", "assets/bullet-symbolic.svg"):
                self.assertTrue((g4 / name).is_file(), name)
            base = (g4 / "base.css").read_text()
            self.assertNotIn("#35A854", base.upper())        # Mint's green accent is gone
            self.assertNotIn('url("assets/checkbox', base)   # green check images removed
            xl = (g4 / "xl.css").read_text()
            self.assertIn("windowcontrols > button:hover", xl)
            self.assertNotIn("-gtk-outline-radius", xl)      # GTK 4 would warn
            self.assertIn(t["accent"], xl)

    def test_libadwaita_block_keeps_the_users_css(self):
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        blk = gtk4.block(REPO / "templates", t, css_variables=False)
        with tempfile.TemporaryDirectory() as tmp:
            css = Path(tmp) / "gtk.css"
            css.write_text("window { font-size: 12pt; }\n")
            self.assertIn("added", gtk4.write(css, blk))
            backup = css.with_name("gtk.css.xl-cheeselooks-backup")
            self.assertEqual(backup.read_text(), "window { font-size: 12pt; }\n")
            self.assertEqual(gtk4.write(css, blk), "")                 # unchanged: nothing to do
            blk2 = blk.replace(t["accent"], "#123456")
            gtk4.write(css, blk2)
            text = css.read_text()
            self.assertEqual(text.count(gtk4.BEGIN), 1)                # replaced, not added twice
            self.assertIn("#123456", text)
            self.assertIn("window { font-size: 12pt; }", text)         # the user's line is kept
            backup.write_text("first backup")
            gtk4.write(css, blk)
            self.assertEqual(backup.read_text(), "first backup")       # backup only the first time
            self.assertIn("removed", gtk4.write(css, None))
            self.assertEqual(css.read_text().strip(), "window { font-size: 12pt; }")
            fresh = Path(tmp) / "new" / "gtk.css"
            gtk4.write(fresh, blk)                                     # no file yet: created
            self.assertTrue(fresh.read_text().startswith(gtk4.BEGIN))

    def test_flatpak_undo_keeps_other_overrides(self):
        text = "[Context]\nfilesystems=~/Music:ro;xdg-config/gtk-4.0:ro;~/.themes:ro;\n[Environment]\nFOO=1\n"
        out = flatpak.remove_ours(text)
        self.assertIn("filesystems=~/Music:ro;", out)
        self.assertNotIn("~/.themes", out)
        self.assertIn("FOO=1", out)                                   # other sections untouched
        only_ours = "[Context]\nfilesystems=~/.themes:ro;xdg-config/gtk-4.0:ro;\n"
        self.assertNotIn("filesystems", flatpak.remove_ours(only_ours))
        # only what we added is removed: a ~/.themes grant you had stays
        kept = flatpak.remove_ours("[Context]\nfilesystems=~/.themes:ro;xdg-config/gtk-4.0:ro;\n",
                                   ["xdg-config/gtk-4.0:ro"])
        self.assertIn("~/.themes:ro", kept)

    def test_theme_thumbnails_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp) / "xl-Cheeselooks"
            install.install(REPO / "templates", tokens.build(defaults(), styles.load(DEFAULT_STYLE)),
                            theme, Path(tmp) / "good")
            for part in ("gtk-3.0", "cinnamon", "metacity-1"):
                data = (theme / part / "thumbnail.png").read_bytes()
                self.assertTrue(data.startswith(b"\x89PNG"), part)

    def test_settings_app_preview_css(self):
        from cheeselooks import app
        t = tokens.build(defaults(), styles.load(REPO / "styles" / "Claude"))
        css = app.SettingsWindow._extra_css(None, t)          # the drawn panel and terminal sample
        self.assertIn(t["panel.w.panel_button.selected_color"], css)
        self.assertEqual(css.count("{"), css.count("}"))              # balanced rules
        controls = {path for path, kind, extra in settings._RULES}
        self.assertIn(("global", "accent"), controls)          # every rule gets a control

    def test_themes_load_save_export_import(self):
        import os, zipfile
        from unittest import mock
        names = [n for n, _f, _b in themes.list_themes()]
        self.assertEqual(names, ["xl-Cheeselooks", "xl-Cheeselooks Dark", "xl-Classic", "xl-Classic Dark",   # xl_cheese's order
                                 "xl-Gummy", "xl-Gummy Dark", "Claude", "Claude Dark", "xl-Pigeon",
                                 "xl-Cakewalk", "xl-Cakewalk Dark", "xl-Bottoms Up", "xl-Bottoms Up Dark",
                                 "Minted", "Minted Dark", "xl-Sa", "xl-Sa Cozy",
                                 "xl-Vintage", "xl-Organ Harvest", "xl-Material Flat",
                                 "xl-CheeseGruv", "xl-CheeseGruv Green Dark"])
        claude = themes.load("Claude")
        self.assertEqual((claude["theme"], claude["style"]["name"], claude["global"]["accent"]),
                         ("Claude", "Claude", "#B85A38"))
        self.assertEqual(claude["global"]["roundness"], 35)          # the style's [defaults] apply
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as home2:
            def use(h):
                return mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": f"{h}/c", "XDG_DATA_HOME": f"{h}/d"})
            with use(home):
                data = copy.deepcopy(claude)
                data["global"]["accent"] = "#2F7DE1"
                themes.save("Blue Claude", data)
                with self.assertRaises(themes.ThemeError):
                    themes.save("Claude", data)                       # built-in names are taken
                with self.assertRaises(themes.ThemeError):
                    themes.save("Blue Claude", data)                  # no silent overwrite
                self.assertEqual(themes.load("Blue Claude")["global"]["accent"], "#2F7DE1")
                themes.save_custom(data, "Claude")
                self.assertEqual((themes.load("Custom")["theme"], themes.based_on()), ("Custom", "Claude"))
                out = themes.export("Blue Claude", data, Path(home) / "blue")
                self.assertEqual(zipfile.ZipFile(out).namelist(), ["theme.json"])   # built-in style: not packed
            with use(home2):
                name, notes = themes.import_file(out)
                self.assertEqual((name, notes), ("Blue Claude", []))
                self.assertEqual(themes.load(name)["global"]["accent"], "#2F7DE1")

    def test_panel_height_apply_and_revert(self):
        from unittest import mock
        from cheeselooks import reload
        store = {"panels-height": "['1:40', '2:30']"}

        def fake_run(cmd, schema, key, value=None):
            if cmd == "get":
                return store.get(key, "''")
            store[key] = value
            return ""
        st = styles.load(DEFAULT_STYLE)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            with mock.patch.object(reload, "_run", fake_run), \
                    mock.patch.object(reload, "available", lambda: True), \
                    mock.patch.object(reload, "apply", lambda *a, **k: []), \
                    mock.patch.object(cli, "_libadwaita", lambda *a: []), \
                    mock.patch.object(cli.paths, "theme_dir", lambda: tmp / "themes" / "xl-Cheeselooks"), \
                    mock.patch.object(cli.paths, "last_good_dir", lambda: tmp / "good"), \
                    mock.patch.object(cli.paths, "settings_file", lambda: tmp / "settings.json"):
                s = defaults()
                cli.apply_to_desktop(s, st)                          # unset: Cinnamon's height untouched
                self.assertEqual(store["panels-height"], "['1:40', '2:30']")
                s["panel"]["panel_height"] = 32
                log = cli.apply_to_desktop(s, st)
                self.assertEqual(store["panels-height"], "['1:32', '2:32']")   # every panel, ids kept
                self.assertIn("panel height set to 32px", log)
                cli.revert_desktop()
                self.assertEqual(store["panels-height"], "['1:40', '2:30']")   # Revert puts it back

    def test_theme_duplicate_and_rename(self):
        import os
        from unittest import mock
        with tempfile.TemporaryDirectory() as home, \
                mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": f"{home}/c", "XDG_DATA_HOME": f"{home}/d"}):
            self.assertEqual(themes.duplicate("xl-Classic"), "xl-Classic copy")      # built-in -> yours
            self.assertEqual(themes.copy_name("xl-Classic"), "xl-Classic copy 2")
            self.assertEqual(themes.load("xl-Classic copy")["style"]["name"], "xl-Classic")
            themes.save_custom(themes.load("xl-Classic copy"), "xl-Classic copy")
            themes.rename("xl-Classic copy", "Blue Classic")
            names = [n for n, _f, _b in themes.list_themes()]
            self.assertIn("Blue Classic", names)
            self.assertNotIn("xl-Classic copy", names)
            self.assertEqual(themes.based_on(), "Blue Classic")                      # Custom follows
            with self.assertRaises(themes.ThemeError):
                themes.rename("Blue Classic", "xl-Gummy")                           # taken
            with self.assertRaises(themes.ThemeError):
                themes.rename("xl-Gummy", "Mine")                                   # built-in
            with self.assertRaises(themes.ThemeError):
                themes.rename("Blue Classic", "x" * 41)                             # too long

    def test_install_and_revert(self):
        st = styles.load(DEFAULT_STYLE)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            theme, good = tmp / "themes" / "xl-Cheeselooks", tmp / "cache" / "last-good"
            s1 = defaults()
            install.install(REPO / "templates", tokens.build(s1, st), theme, good, s1)
            self.assertTrue((theme / "index.theme").is_file())
            self.assertNotIn("{{", (theme / "index.theme").read_text())

            s2 = settings.apply_preset(defaults(), {"global": {"accent": "#2E9E92"}})
            install.install(REPO / "templates", tokens.build(s2, st), theme, good, s2)
            self.assertTrue((good / "theme" / "index.theme").is_file())

            restored = install.revert(theme, good)
            self.assertEqual(restored["global"]["accent"], settings.DEFAULTS["global"]["accent"])

    def test_cinnamon_theme(self):
        st = styles.load(DEFAULT_STYLE)
        s = settings.apply_preset(defaults(), json.loads(
            (REPO / "presets/panel/coral-night-panel.json").read_text()))
        t = tokens.build(s, st)
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp) / "xl-Cheeselooks"
            install.install(REPO / "templates", t, theme, Path(tmp) / "good")
            css = (theme / "cinnamon" / "cinnamon.css").read_text()
            self.assertNotIn("{{", css)
            # grouped window list: a pinned app with no window is flat, a running one raised
            flat = css.rsplit("\n.grouped-window-list-item-box {", 1)[1].split("}", 1)[0]   # ours, after Mint-Y's
            self.assertIn("background-color: transparent;", flat)
            self.assertIn("box-shadow: none;", flat)
            self.assertIn(".window-list-item-box,\n.grouped-window-list-item-box:active,", css)
            self.assertFalse(any(theme.rglob("*.part")))          # parts are only included
            self.assertTrue((theme / "cinnamon" / "assets" / "switch-on.svg").is_file())
            self.assertTrue((theme / "cinnamon" / "common-assets" / "misc" / "close.svg").is_file())
            self.assertIn(f"rgba({t['panel.panel_rgb']}, 0.7)", css)   # separate dark panel at 70%
            self.assertTrue(t["panel.panel"].startswith("#2") or t["panel.panel"].startswith("#3"))
            self.assertNotIn("#35a854", css.lower())             # no Mint green left
            self.assertEqual(css.count("{"), css.count("}"))

    def test_find_style_by_name_not_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            mine = Path(tmp) / "xl-Cheeselooks"                 # a copy, renamed only inside
            mine.mkdir()
            (mine / "style.toml").write_text(
                (REPO / "styles" / "xl-Cheeselooks" / "style.toml").read_text()
                .replace('name = "xl-Cheeselooks"', 'name = "xl-Cheeselooks-mine"', 1))
            dirs = [Path(tmp), REPO / "styles"]
            self.assertEqual(styles.find("xl-Cheeselooks", dirs).path.parent, REPO / "styles" / "xl-Cheeselooks")
            self.assertEqual(styles.find("xl-Cheeselooks-mine", dirs).path.parent, mine)

    def test_recess_layer(self):
        pal_ = palette.derive("#FA8562", "#F5F5F5", "#303030")
        css = styles.edge_css({"border": "border_strong",
                               "recess": {"color": "black", "alpha": 0.1, "light": "white", "light_alpha": 0.5}},
                              pal_, 50)
        # dark up-left, light down-right: they never overlap
        self.assertTrue(css["shadow"].startswith("1px 1px 0 rgba(255, 255, 255, 0.5), -1px -1px 0 rgba(0, 0, 0, 0.1)"))
        self.assertEqual(css["inset_shadow"], "none")             # outside the button: not for joined groups
        errors, _w = styles.check({"name": "R", "edges": {"raised": {"recess": {"color": "black", "light": "nope"}}}})
        self.assertTrue(any("light" in e for e in errors))

    def test_focus_ring(self):
        st = styles.load(REPO / "styles" / "Claude")       # a style that leaves the ring's colour to Mint-Y's
        s = defaults()
        t = tokens.build(s, st)
        self.assertEqual((t["focus.style"], t["focus.width"]), ("dashed", "1"))   # Mint-Y's default
        self.assertIn("0.25)", t["focus.ring"])
        s["details"]["focus_ring"].update(custom=True, color="#3366CC")          # a colour only
        t = tokens.build(s, st)
        self.assertEqual((t["focus.style"], t["focus.width"], t["focus.ring"]),
                         ("dashed", "1", "rgba(51, 102, 204, 1)"))                 # still dashed, 1px
        s["details"]["focus_ring"].update(style="dotted", width=2)
        t = tokens.build(s, st)
        self.assertEqual((t["focus.style"], t["focus.width"]), ("dotted", "2"))
        s["details"]["focus_ring"]["width"] = 0
        self.assertEqual(tokens.build(s, st)["focus.style"], "none")              # width 0: off

    def test_button_color(self):
        base = styles.load(DEFAULT_STYLE)
        plain = tokens.build(defaults(), base)
        widgets = {**base.widgets, "button": {**base.widgets.get("button", {}), "color": "darker(button, 0.1)"}}
        st = styles.Style(**{**base.__dict__, "widgets": widgets})
        t = tokens.build(defaults(), st)
        self.assertEqual(t["button"], palette.darker(plain["button"], 0.1))      # read once, not twice
        self.assertNotEqual(t["button_hover"], plain["button_hover"])           # the hover follows it
        self.assertIn(t["button_top"], t["button_grad"])
        _e, warnings = styles.check({"name": "B", "widgets": {"button": {"color": "darker(button, 0.1)"}}})
        self.assertFalse(any("button.color" in w for w in warnings))

    def test_notification_kinds(self):
        base = styles.load(DEFAULT_STYLE)
        s = defaults()
        s["panel"]["notification_opacity"] = 80
        for kind, want in (("line", "border-top: 4px solid"), ("flat", "border: none;"),
                           ("bordered", "border: 1px solid")):
            st = styles.Style(**{**base.__dict__, "notification": {"kind": kind}})
            t = tokens.build(s, st)
            self.assertIn(want, t["notification.css"])
            self.assertEqual(t["notification.opacity"], "0.8")
        plain = styles.Style(**{**base.__dict__, "notification": {}})    # a style that doesn't set it
        self.assertIn("border-top: 4px solid", tokens.build(s, plain)["notification.css"])  # default: line
        errors, _w = styles.check({"name": "N", "notification": {"kind": "wavy"}})
        self.assertTrue(any("notification.kind" in e for e in errors))

    def test_gtk3_css_parses_at_extremes(self):
        """GTK's own parser accepts the CSS at Depth 0 and 100 (a shadow list
        joined with a "none" once broke the preview at Depth 0)."""
        try:
            import gi
            gi.require_version("Gtk", "3.0")
            from gi.repository import Gtk
        except (ImportError, ValueError):
            self.skipTest("no GTK 3")
        for depth, unfocused in ((0, 0), (100, 100), (50, 70)):
            s = defaults()
            s["style"].update(depth=depth, unfocused_depth=unfocused)
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "theme"
                install.build(REPO / "templates", tokens.build(s, styles.load(DEFAULT_STYLE)), out)
                errors = []
                prov = Gtk.CssProvider()
                prov.connect("parsing-error", lambda _p, sec, err: errors.append(
                    f"{sec.get_file().get_basename() if sec.get_file() else ''}:{sec.get_start_line() + 1}: {err.message}"))
                try:
                    prov.load_from_path(str(out / "gtk-3.0" / "gtk.css"))
                except Exception as exc:       # GLib raises on the first error too
                    errors.append(str(exc))
                self.assertEqual(errors, [], f"depth {depth}, unfocused {unfocused}")

    def test_colors_from_a_picture(self):
        try:
            import gi
            gi.require_version("GdkPixbuf", "2.0")
            from gi.repository import GdkPixbuf
        except (ImportError, ValueError):
            self.skipTest("no GdkPixbuf")
        from cheeselooks import imagecolors
        # a mostly grey picture with a band of deep blue: the blue is the accent
        w, h = 40, 40
        data = bytearray()
        for y in range(h):
            for x in range(w):
                data += bytes((40, 90, 200)) if 15 <= y < 25 else bytes((128, 128, 128))
        pix = GdkPixbuf.Pixbuf.new_from_data(bytes(data), GdkPixbuf.Colorspace.RGB, False, 8, w, h, w * 3)
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "p.png"
            pix.savev(str(f), "png", [], [])
            found = imagecolors.colors(f)
        self.assertGreaterEqual(len(found), 2)
        r, g, b = palette.to_rgb(found[0])
        self.assertGreater(b, r + 60)                       # the blue comes first, before the grey
        acc = imagecolors.accent(found)
        self.assertGreater(palette.to_rgb(acc)[2], palette.to_rgb(acc)[0])

    def test_dividers(self):
        base = styles.load(DEFAULT_STYLE)
        s = defaults()
        s["global"].update(bg="#2C2C2C", text="#E6E6E6")
        t = tokens.build(s, base)
        self.assertGreater(palette.luminance(t["dividers"]), palette.luminance("#2C2C2C"))   # default: lighter
        dark = styles.Style(**{**base.__dict__, "dividers": "darker(bg, 0.35)"})
        t = tokens.build(s, dark)
        self.assertLess(palette.luminance(t["dividers"]), palette.luminance("#2C2C2C"))      # the style's: darker
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "theme"
            install.build(REPO / "templates", t, out)
            css = (out / "gtk-3.0" / "base.css").read_text()
        self.assertIn(t["dividers"], css)
        self.assertEqual(styles.check({"name": "N", "dividers": "nope"})[0][0][:8], "dividers")

    def test_menu_category_colour(self):
        base = styles.load(DEFAULT_STYLE)
        plain = styles.Style(**{**base.__dict__, "panel": {}})           # a style that doesn't set it
        t = tokens.build(defaults(), plain)
        self.assertEqual(t["menu.category"], palette.mix(t["menu.menu_bg"], t["menu.text"], 0.123))  # Mint-Y's grey
        accent = styles.Style(**{**base.__dict__, "panel": {**base.panel, "menu_category": "accent"}})
        t = tokens.build(defaults(), accent)
        self.assertEqual((t["menu.category"], t["menu.category_fg"]), (t["menu.accent"], t["menu.accent_fg"]))
        errors, _w = styles.check({"name": "N", "panel": {"menu_category": "accent"}})
        self.assertEqual(errors, [])

    def test_menu_hover_colour(self):
        base = styles.load(DEFAULT_STYLE)
        plain = styles.Style(**{**base.__dict__, "panel": {}})           # a style that doesn't set it
        solid = defaults()
        solid["panel"]["menu_opacity"] = 100     # below 99% the hover grows (see the next tests)
        t = tokens.build(solid, plain)
        self.assertEqual((t["menu.main_hover"], t["menu.main_hover_fg"]), (t["menu.menu_hover"], t["menu.text"]))
        self.assertEqual(t["menu.fav_main_hover"], t["menu.fav_hover"])
        accent = styles.Style(**{**base.__dict__, "panel": {"menu_hover": "accent"}})
        t = tokens.build(solid, accent)
        self.assertEqual((t["menu.main_hover"], t["menu.main_hover_fg"]), (t["menu.accent"], t["menu.accent_fg"]))
        # the favorites column is darker: its hover is too, by as much
        dm = palette.luminance(t["menu.menu_bg"]) - palette.luminance(t["menu.fav_bg"])
        self.assertGreater(dm, 0)
        self.assertLess(palette.luminance(t["menu.fav_main_hover"]), palette.luminance(t["menu.accent"]))
        fav = styles.Style(**{**base.__dict__, "panel": {"menu_hover": "accent", "menu_fav_hover": "#334455"}})
        self.assertEqual(tokens.build(solid, fav)["menu.fav_main_hover"], "#334455")
        own = styles.Style(**{**base.__dict__, "panel": {"menu_hover": "#DDEEFF", "menu_hover_fg": "#112233"}})
        self.assertEqual(tokens.build(solid, own)["menu.main_hover_fg"], "#112233")
        errors, _w = styles.check({"name": "N", "panel": {"menu_hover": "accent", "menu_hover_fg": "accent_fg",
                                                          "menu_fav_hover": "accent"}})
        self.assertEqual(errors, [])

    def test_suggested_near_title_bar(self):
        st = styles.load(DEFAULT_STYLE)
        s = defaults()
        s["global"]["accent"] = "#7A9CCF"                         # xl-Classic Dark: a blue accent...
        s["window_borders"].update(separate_colors=True, title_bar="#5178B2", title_text="#FFFFFF")
        t = tokens.build(s, st)                                    # ...on a blue title bar
        self.assertEqual(t["wbp.sug.border"], t["wbp.w.button.border"])
        self.assertIn("bd.wbp.sug.shadow", t)
        s["global"]["accent"] = "#FA8562"                          # coral on blue: its own edges
        t = tokens.build(s, st)
        self.assertEqual(t["wbp.sug.border"], t["wbp.w.suggested.border"])

    def test_reload_swap_link(self):
        # Apply reloads by switching to a hidden link to our own theme and back
        # (Mint-Y flashed before): made beside the theme, removed after
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp) / "xl-Cheeselooks"
            (theme / "gtk-3.0").mkdir(parents=True)
            swap = reload._make_swap(theme, "xl-Cheeselooks")
            self.assertEqual(swap.name, ".xl-Cheeselooks-reloading")
            self.assertTrue((swap / "gtk-3.0").is_dir())             # the same theme, another name
            self.assertEqual(reload._make_swap(theme, "xl-Cheeselooks"), swap)   # a leftover is replaced
            reload._remove_swap(swap)
            self.assertFalse(swap.is_symlink() or swap.exists())
            self.assertTrue(theme.is_dir())                          # the theme itself untouched
            self.assertIsNone(reload._make_swap(Path(tmp) / "missing", "missing"))

    def test_qt_colors_switch(self):
        from unittest import mock
        import os
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            own_profile = "# mine\nexport PATH=$PATH:~/bin\n"
            (home / ".profile").write_text(own_profile)
            conf = home / ".config" / "qt5ct" / "qt5ct.conf"
            conf.parent.mkdir(parents=True)
            conf.write_text("[Appearance]\nicon_theme=Mint-Y\nstandard_dialogs=default\n\n[Fonts]\nfixed=Mono\n")
            original_conf = conf.read_text()
            share = home / ".local" / "share"
            env = {"XDG_CONFIG_HOME": str(home / ".config"), "XDG_DATA_HOME": str(share)}
            with mock.patch.dict(os.environ, env), \
                 mock.patch.object(qt.paths, "HOME", home), \
                 mock.patch.object(qt, "qt5ct_installed", return_value=True), \
                 mock.patch.object(qt, "flatpak_qt_apps", return_value=["org.videolan.VLC"]):
                os.environ.pop("QT_QPA_PLATFORMTHEME", None)
                os.environ.pop("QT_STYLE_OVERRIDE", None)
                t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
                qt.enable(t)
                scheme = qt.scheme_file().read_text()
                self.assertIn("#ff" + t["accent"].lstrip("#").lower(), scheme)       # highlight = accent
                text = conf.read_text()
                self.assertIn(f"color_scheme_path={qt.scheme_file()}", text)
                self.assertIn("custom_palette=true", text)
                self.assertIn("icon_theme=Mint-Y", text)                                # yours kept
                self.assertIn("standard_dialogs=default", text)                         # your choice kept
                self.assertIn("[Fonts]\nfixed=Mono", text)
                self.assertIn(f"stylesheets={qt.qss_file()}", text)
                qss = qt.qss_file().read_text()
                self.assertIn(f"QMenuBar {{ background-color: {t['header']};", qss)        # the title bar colour
                self.assertIn(t["w.menu_item.hover_top"], qss)                         # GTK's menu hover, not the accent
                profile = (home / ".profile").read_text()
                self.assertIn(qt.PROFILE_LINE, profile)
                self.assertTrue(profile.startswith("# mine"))
                kde = qt.kdeglobals_file("org.videolan.VLC").read_text()
                self.assertIn("[Colors:Selection]", kde)
                override = share / "flatpak" / "overrides" / "org.videolan.VLC"
                self.assertIn("QT_QPA_PLATFORMTHEME=kde", override.read_text())
                self.assertIsNone(qt.pending_notice())                                  # nothing of yours replaced
                qt.enable(t)                                                            # a second Apply
                self.assertEqual((home / ".profile").read_text().count(qt.PROFILE_START), 1)
                qt.disable()
                self.assertEqual(conf.read_text(), original_conf)                       # put back as it was
                self.assertFalse(qt.scheme_file().exists())
                self.assertFalse(qt.qss_file().exists())
                self.assertFalse(qt.kdeglobals_file("org.videolan.VLC").exists())
                self.assertFalse(override.exists())                                     # nothing of ours left
                self.assertEqual((home / ".profile").read_text(), own_profile)
                self.assertFalse(qt.active())

                # A Qt setup of yours: ours takes its place, yours is kept and comes back
                kvantum = "[Appearance]\nstyle=kvantum\ncustom_palette=true\ncolor_scheme_path=/mine.conf\n"
                conf.write_text(kvantum)
                (home / ".profile").write_text("export QT_STYLE_OVERRIDE=kvantum\n")
                override.write_text("[Context]\nfilesystems=xdg-config/Kvantum:ro\n\n"
                                    "[Environment]\nQT_STYLE_OVERRIDE=kvantum\n")
                own_override = override.read_text()
                qt.kdeglobals_file("org.videolan.VLC").write_text("[Colors:Window]\nBackgroundNormal=1,2,3\n")
                qt.enable(t)
                text = conf.read_text()
                self.assertIn("style=Fusion", text)                                     # Kvantum ignores colours
                self.assertIn(f"color_scheme_path={qt.scheme_file()}", text)
                self.assertTrue(conf.with_name("qt5ct.conf" + qt.BACKUP).exists())
                profile = (home / ".profile").read_text()
                self.assertTrue(profile.startswith("export QT_STYLE_OVERRIDE=kvantum"))  # your line untouched...
                self.assertIn("unset QT_STYLE_OVERRIDE", profile)                       # ...ours, after it, wins
                ov = override.read_text()
                self.assertIn("QT_QPA_PLATFORMTHEME=kde", ov)
                self.assertIn("QT_STYLE_OVERRIDE=\n", ov)
                self.assertIn("filesystems=xdg-config/Kvantum:ro", ov)                 # the rest of it kept
                notice = qt.pending_notice()
                self.assertIn("qt5ct", notice)
                self.assertIn("org.videolan.VLC", notice)
                qt.notice_shown()
                self.assertIsNone(qt.pending_notice())                                  # once only
                qt.enable(t)                                                            # next Apply: no new notice
                self.assertIsNone(qt.pending_notice())
                qt.disable()
                self.assertEqual(conf.read_text(), kvantum)
                self.assertEqual((home / ".profile").read_text(), "export QT_STYLE_OVERRIDE=kvantum\n")
                self.assertEqual(override.read_text(), own_override)
                self.assertEqual(qt.kdeglobals_file("org.videolan.VLC").read_text(),
                                 "[Colors:Window]\nBackgroundNormal=1,2,3\n")

            # Leftovers of our own (earlier versions, the experiment script) aren't
            # "your setup": no notice, and switching off tidies them away
            with mock.patch.dict(os.environ, env), \
                 mock.patch.object(qt.paths, "HOME", home), \
                 mock.patch.object(qt, "qt5ct_installed", return_value=True), \
                 mock.patch.object(qt, "flatpak_qt_apps", return_value=["org.videolan.VLC"]):
                (home / ".profile").write_text("# mine\n")
                conf.write_text(f"[Appearance]\ncustom_palette=true\ncolor_scheme_path={qt.scheme_file()}\n")
                override.write_text("[Environment]\nQT_QPA_PLATFORMTHEME=kde\n")
                qt.kdeglobals_file("org.videolan.VLC").write_text("[General]\nColorScheme=xl-Cheeselooks\n")
                qt.enable(t)
                self.assertIsNone(qt.pending_notice())
                self.assertFalse(conf.with_name("qt5ct.conf" + qt.BACKUP).exists())
                # the watcher's round trip: off and back on, silently
                qt.disable(set_aside=True)
                self.assertFalse(qt.active())
                qt.enable(t)
                self.assertIsNone(qt.pending_notice())
                self.assertTrue(qt.active())
                qt.disable()
                self.assertFalse(conf.exists())                                       # nothing of ours left
                self.assertFalse(override.exists())
                self.assertFalse(qt.kdeglobals_file("org.videolan.VLC").exists())
        self.assertTrue(settings.DEFAULTS["integration"]["qt_colors"])                  # on by default

    def test_renamed_claude_styles(self):
        # xl-Claude and xl-Claude-Dark lost their xl- (xl_cheese): settings and
        # themes saved with the old names still find them
        for old, new in (("xl-Claude", "Claude"), ("xl-Claude-Dark", "Claude-Dark")):
            data = settings.from_dict({"style": {"name": old}})
            self.assertEqual(data["style"]["name"], new)
            self.assertEqual(cli._load_style(new, None).name, new)

    def test_a_new_user_starts_from_the_theme_file(self):
        # no settings yet: the default theme as its file has it, not the bare
        # defaults (xl_cheese: the first Apply gave a white terminal)
        missing = Path(tempfile.mkdtemp()) / "settings.json"
        first = settings.load(missing)
        self.assertEqual(first, themes.load(settings.DEFAULTS["theme"]))
        self.assertEqual((first["terminal"]["separate_colors"], first["terminal"]["bg"]), (True, "#2B2B2B"))

    def test_first_apply_and_revert_for_a_new_user(self):
        # xl_cheese's fresh-user test, 23 Nov: on Mint-Y, the first Apply failed
        # (no last-good folder for the panel height); Revert didn't bring Mint-Y
        # back; Revert from Dark to light kept dark title bars (no restart)
        import os
        from unittest import mock
        from cheeselooks import paths, watch, flatpak
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = {"XDG_CONFIG_HOME": str(home / ".config"), "XDG_DATA_HOME": str(home / ".local/share"),
                   "XDG_CACHE_HOME": str(home / ".cache")}
            gs = {("org.cinnamon.theme", "name"): "Mint-Y-Dark-Aqua",
                  ("org.cinnamon.desktop.interface", "gtk-theme"): "Mint-Y-Aqua",
                  ("org.cinnamon.desktop.wm.preferences", "theme"): "Mint-Y",
                  ("org.cinnamon.desktop.interface", "icon-theme"): "Mint-Y-Sand",
                  ("org.cinnamon.desktop.wm.preferences", "button-layout"): ":minimize,maximize,close"}
            restarts = []
            r = cli.reload
            with mock.patch.dict(os.environ, env), mock.patch.object(paths, "HOME", home), \
                    mock.patch.object(r, "available", return_value=True), \
                    mock.patch.object(r, "get", side_effect=lambda sc, k: gs.get((sc, k))), \
                    mock.patch.object(r, "set_value", side_effect=lambda sc, k, v: gs.__setitem__((sc, k), v) or True), \
                    mock.patch.object(r, "_run", return_value=""), \
                    mock.patch.object(r, "panel_heights_raw", return_value="['1:40']"), \
                    mock.patch.object(r, "panel_height", return_value=40), \
                    mock.patch.object(r, "set_panel_height", return_value="panel height set"), \
                    mock.patch.object(r, "restore_panel_heights", return_value="panel height back"), \
                    mock.patch.object(r, "overlay_scrollbars", return_value=None), \
                    mock.patch.object(r, "set_adw_accent", return_value=None), \
                    mock.patch.object(r, "restart_cinnamon", side_effect=lambda: restarts.append(1) or "restarted"), \
                    mock.patch.object(r.time, "sleep"), \
                    mock.patch.object(watch, "enable", return_value=[]), \
                    mock.patch.object(flatpak, "enable", return_value=[]), \
                    mock.patch.object(flatpak, "available", return_value=False):
                def apply(name):
                    data = themes.load(name)
                    data["panel"]["panel_height"] = 44          # a chosen height: saved for Revert
                    return cli.apply_to_desktop(data, cli.style_or_stand_in(data)[0], activate=True)
                apply("xl-Cheeselooks")                             # the first Apply: no error
                self.assertEqual(gs[cli.THEME_KEY], "Theme-Roller")
                data, log = cli.revert_desktop()                    # Mint-Y comes back
                self.assertIsNone(data)
                self.assertEqual(gs[cli.THEME_KEY], "Mint-Y-Aqua")
                self.assertEqual(gs[("org.cinnamon.theme", "name")], "Mint-Y-Dark-Aqua")
                self.assertEqual(gs[("org.cinnamon.desktop.wm.preferences", "theme")], "Mint-Y")
                self.assertIn("panel height back", log)
                self.assertTrue(watch.set_aside_file().exists())    # our colors out of apps
                apply("xl-Cheeselooks")
                apply("xl-Cheeselooks Dark")                         # over ours: no desktop.json
                self.assertFalse((paths.last_good_dir() / cli.DESKTOP_FILE).exists())
                restarts.clear()
                data, log = cli.revert_desktop()                    # back to xl-Cheeselooks...
                self.assertEqual(data["theme"], "xl-Cheeselooks")
                self.assertEqual(gs[cli.THEME_KEY], "Theme-Roller")
                self.assertEqual(restarts, [1])                      # ...and its window borders

    def test_upgrade_from_the_xl_cheeselooks_name(self):
        # 0.9.0 named the theme and icons xl-Cheeselooks; now Theme-Roller (Mint's
        # Themes settings says which tool made it). The next Apply moves over:
        # settings to the new name, the old theme kept for Revert, old folders gone
        import os
        from unittest import mock
        from cheeselooks import paths, watch, flatpak, icons
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = {"XDG_CONFIG_HOME": str(home / ".config"), "XDG_DATA_HOME": str(home / ".local/share"),
                   "XDG_CACHE_HOME": str(home / ".cache")}
            gs = {("org.cinnamon.theme", "name"): "xl-Cheeselooks",
                  ("org.cinnamon.desktop.interface", "gtk-theme"): "xl-Cheeselooks",
                  ("org.cinnamon.desktop.wm.preferences", "theme"): "xl-Cheeselooks",
                  ("org.cinnamon.desktop.interface", "icon-theme"): "xl-Cheeselooks",
                  ("org.cinnamon.desktop.wm.preferences", "button-layout"): ":minimize,maximize,close"}
            r = cli.reload
            with mock.patch.dict(os.environ, env), mock.patch.object(paths, "HOME", home), \
                    mock.patch.object(r, "available", return_value=True), \
                    mock.patch.object(r, "get", side_effect=lambda sc, k: gs.get((sc, k))), \
                    mock.patch.object(r, "set_value", side_effect=lambda sc, k, v: gs.__setitem__((sc, k), v) or True), \
                    mock.patch.object(r, "_run", return_value=""), \
                    mock.patch.object(r, "panel_heights_raw", return_value="['1:40']"), \
                    mock.patch.object(r, "panel_height", return_value=40), \
                    mock.patch.object(r, "overlay_scrollbars", return_value=None), \
                    mock.patch.object(r, "set_adw_accent", return_value=None), \
                    mock.patch.object(r, "restart_cinnamon", return_value="restarted"), \
                    mock.patch.object(r.time, "sleep"), \
                    mock.patch.object(icons, "_reload", return_value=True), \
                    mock.patch.object(watch, "enable", return_value=[]), \
                    mock.patch.object(flatpak, "enable", return_value=[]), \
                    mock.patch.object(flatpak, "available", return_value=False):
                self.assertTrue(watch.is_ours("xl-Cheeselooks"))           # the watcher leaves it alone meanwhile
                old = home / ".themes" / "xl-Cheeselooks"                  # what 0.9.0 left
                (old / "gtk-3.0").mkdir(parents=True)
                (old / "gtk-3.0" / "gtk.css").write_text("/* 0.9.0 */")
                (old.parent / ".xl-Cheeselooks.settings.json").write_text(json.dumps(themes.load("xl-Gummy")))
                old_icons = home / ".icons" / "xl-Cheeselooks"
                old_icons.mkdir(parents=True)
                icons._save_state({"on": True, "previous": "Mint-Y-Sand"})
                data = themes.load("xl-Cheeselooks")
                data["icons"]["enabled"] = True
                cli.apply_to_desktop(data, cli.style_or_stand_in(data)[0], activate=True)
                for key in [(sc, k) for sc, k, _f, _p in r.THEME_KEYS]:
                    self.assertEqual(gs[key], "Theme-Roller", key)
                self.assertEqual(gs[icons.KEY], "Theme-Roller")
                self.assertTrue((home / ".themes" / "Theme-Roller" / "gtk-3.0").is_dir())
                self.assertFalse(old.exists())
                self.assertFalse((old.parent / ".xl-Cheeselooks.settings.json").exists())
                self.assertFalse(old_icons.exists())
                self.assertEqual(icons._load_state()["previous"], "Mint-Y-Sand")   # your icons still remembered
                self.assertEqual((paths.last_good_dir() / "theme" / "gtk-3.0" / "gtk.css").read_text(), "/* 0.9.0 */")
                data, _log = cli.revert_desktop()                          # Revert: the 0.9.0 theme
                self.assertEqual(data["theme"], "xl-Gummy")
                self.assertEqual(gs[cli.THEME_KEY], "Theme-Roller")

    def test_qt_scheme_renamed_from_xl_cheeselooks(self):
        # 0.9.0's Qt scheme was xl-Cheeselooks; now Theme-Roller. The next Apply:
        # one ~/.profile block (the new one), the old files gone, qt5ct pointed at the new
        import os
        from unittest import mock
        from cheeselooks import paths
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(home / ".config"),
                                              "XDG_DATA_HOME": str(home / ".local/share")}), \
                    mock.patch.object(paths, "HOME", home), \
                    mock.patch.object(qt, "qt5ct_installed", return_value=True), \
                    mock.patch.object(qt, "flatpak_qt_apps", return_value=[]):
                old_start, old_end = qt.OLD_PROFILE_STARTS[0], qt.OLD_PROFILE_ENDS[0]
                qt.profile_file().write_text(f"# mine\nexport EDITOR=xed\n\n{old_start}\n{qt.PROFILE_LINE}\n"
                                             f"unset {qt.STYLE_ENV}\n{old_end}\n")
                old_conf = qt.qt5ct_dir() / "colors" / "xl-Cheeselooks.conf"
                old_qss = qt.qt5ct_dir() / "qss" / "xl-Cheeselooks.qss"
                for f, text in ((old_conf, "# Written by xl-Cheeselooks (Integration: Qt apps).\n"),
                                (old_qss, "/* # Written by xl-Cheeselooks (Integration: Qt apps). */\n")):
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(text)
                qt._save_state({"files": {str(old_conf): "created", str(old_qss): "created"}})
                qt.enable(tokens.build(defaults(), styles.load(DEFAULT_STYLE)))
                profile = qt.profile_file().read_text()
                self.assertEqual(profile.count(qt.PROFILE_LINE), 1)
                self.assertIn(qt.PROFILE_START, profile)
                self.assertNotIn(old_start, profile)
                self.assertIn("export EDITOR=xed", profile)                        # yours kept
                self.assertFalse(old_conf.exists() or old_qss.exists())
                self.assertTrue(qt.scheme_file().name == "Theme-Roller.conf" and qt.scheme_file().exists())
                self.assertIn("Theme-Roller.conf", (qt.qt5ct_dir() / "qt5ct.conf").read_text())
                qt.disable()                                                         # off: nothing of ours left
                self.assertNotIn(qt.PROFILE_START, qt.profile_file().read_text())
                self.assertFalse(qt.scheme_file().exists())

    def test_remove_from_desktop(self):
        # theme-roller remove (before uninstalling): our theme settings back to
        # Mint's defaults, our files and colors gone, the watcher off; your
        # settings and your own themes kept
        import os
        from unittest import mock
        from cheeselooks import remove, watch, gtk4, paths
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = {"XDG_CONFIG_HOME": str(home / ".config"), "XDG_DATA_HOME": str(home / ".local/share"),
                   "XDG_CACHE_HOME": str(home / ".cache")}
            gs = {("org.cinnamon.theme", "name"): "xl-Cheeselooks",
                  ("org.cinnamon.desktop.interface", "gtk-theme"): "xl-Cheeselooks",
                  ("org.cinnamon.desktop.wm.preferences", "theme"): "Mint-Y-Aqua"}       # someone else's: kept
            resets = []

            def run(*args):
                if args[0] == "reset":
                    resets.append(args[1:])
                    gs[args[1:]] = "Mint-Y"
                return ""
            with mock.patch.dict(os.environ, env), mock.patch.object(paths, "HOME", home), \
                    mock.patch.object(remove.reload, "available", return_value=True), \
                    mock.patch.object(remove.reload, "get", side_effect=lambda sc, k: gs.get((sc, k))), \
                    mock.patch.object(remove.reload, "_run", side_effect=run), \
                    mock.patch.object(watch.subprocess, "run"), \
                    mock.patch.object(remove.flatpak, "disable", return_value=False):
                (paths.theme_dir() / "gtk-3.0").mkdir(parents=True)
                paths.last_good_dir().mkdir(parents=True)
                watch.autostart_file().parent.mkdir(parents=True)
                watch.autostart_file().write_text("[Desktop Entry]\n")
                paths.gtk4_css().parent.mkdir(parents=True)
                paths.gtk4_css().write_text("/* mine */\n")
                gtk4.write(paths.gtk4_css(), gtk4.block(paths.templates_dir(),
                           tokens.build(defaults(), styles.load(DEFAULT_STYLE)), css_variables=True))
                self.assertIn("accent", paths.gtk4_css().read_text())
                settings.save(defaults(), paths.settings_file())
                mine = home / ".local/share/theme-roller/themes/Mine.json"
                mine.parent.mkdir(parents=True)
                mine.write_text("{}")
                remove.remove()
                self.assertFalse(paths.theme_dir().exists())
                self.assertFalse(paths.cache_dir().exists())
                self.assertFalse(watch.autostart_file().exists())
                self.assertEqual(paths.gtk4_css().read_text().strip(), "/* mine */")    # yours kept, ours gone
                self.assertEqual(sorted(resets), [("org.cinnamon.desktop.interface", "gtk-theme"),
                                                  ("org.cinnamon.theme", "name")])
                self.assertEqual(gs[("org.cinnamon.desktop.wm.preferences", "theme")], "Mint-Y-Aqua")
                self.assertTrue(paths.settings_file().exists() and mine.exists())
                self.assertEqual(set(remove.leftovers()), {paths.config_dir(), mine.parents[1]})
                remove.remove(everything=True)                       # also delete my settings and themes
                self.assertEqual(remove.leftovers(), [])
                self.assertFalse(paths.settings_file().exists() or mine.exists())
                self.assertEqual(watch.run(), 0)                     # the package's watcher: nothing to do

    def test_leftovers_after_uninstalling_do_nothing(self):
        # uninstalled without Remove from my desktop (xl_cheese, 3 Dec 2026): the
        # ~/.profile block only sets Qt's theme while the program is there, and
        # GTK 4's block says how to take it out
        import os
        import subprocess
        from unittest import mock
        from cheeselooks import gtk4, paths
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            prog = home / "bin" / "theme-roller"
            prog.parent.mkdir()
            prog.write_text("#!/bin/sh\n")
            prog.chmod(0o755)
            env = {"XDG_CONFIG_HOME": str(home / ".config"), "XDG_DATA_HOME": str(home / ".local/share")}
            with mock.patch.dict(os.environ, env), mock.patch.object(paths, "HOME", home), \
                    mock.patch.object(qt, "qt5ct_installed", return_value=True), \
                    mock.patch.object(qt, "flatpak_qt_apps", return_value=[]), \
                    mock.patch.object(qt, "program", return_value=str(prog)):
                # an older, unguarded block is replaced at the next Apply
                qt.profile_file().write_text(f"# mine\n\n{qt.PROFILE_START}\n{qt.PROFILE_LINE}\n"
                                             f"unset {qt.STYLE_ENV}\n{qt.PROFILE_END}\n")
                qt.enable(tokens.build(defaults(), styles.load(DEFAULT_STYLE)))
                profile = qt.profile_file().read_text()
                self.assertEqual(profile.count(qt.PROFILE_START), 1)
                self.assertIn(f'if [ -x "{prog}" ]; then', profile)
                self.assertTrue(profile.startswith("# mine"))
                qt.enable(tokens.build(defaults(), styles.load(DEFAULT_STYLE)))     # unchanged the next time
                self.assertEqual(qt.profile_file().read_text(), profile)

                def qt_theme() -> str:
                    clean = {k: v for k, v in os.environ.items() if not k.startswith("QT_")}
                    return subprocess.run(["sh", "-c", f'. "{qt.profile_file()}"; echo "$QT_QPA_PLATFORMTHEME"'],
                                          capture_output=True, text=True, env=clean).stdout.strip()
                self.assertEqual(qt_theme(), "qt5ct")            # installed
                prog.unlink()
                self.assertEqual(qt_theme(), "")                 # uninstalled: Qt apps as before
            block = gtk4.block(REPO / "templates", tokens.build(defaults(), styles.load(DEFAULT_STYLE)),
                               css_variables=True)
            self.assertTrue(block.startswith(gtk4.BEGIN + "\n" + gtk4.NOTE))
            self.assertIn("theme-roller remove", block)

    def test_watcher_autostart_when_installed(self):
        # installed, the package's /etc/xdg/autostart entry starts the watcher (and
        # goes with the package); remove() hides it for you, Apply shows it again
        import os
        from unittest import mock
        from cheeselooks import watch
        with tempfile.TemporaryDirectory() as tmp:
            system = Path(tmp) / "xdg-autostart"
            system.mkdir()
            (system / watch.AUTOSTART_NAME).write_text("[Desktop Entry]\nExec=theme-roller watch\n")
            env = {"XDG_CONFIG_HOME": str(Path(tmp) / "config"), "THEME_ROLLER_SYSTEM_AUTOSTART": str(system)}
            with mock.patch.dict(os.environ, env), mock.patch.object(watch.subprocess, "run"), \
                    mock.patch.object(watch.subprocess, "Popen"), \
                    mock.patch.object(watch, "running", return_value=True):
                watch.enable()
                self.assertFalse(watch.autostart_file().exists())          # the package's entry does it
                watch.disable()
                self.assertFalse(watch.autostart_file().exists())          # nothing left in autostart
                self.assertTrue(watch.off_file().exists())                 # the watcher stays off for you
                with mock.patch.object(watch.paths, "settings_file", return_value=watch.off_file()):
                    self.assertEqual(watch.run(), 0)
                watch.enable()                                            # the next Apply
                self.assertFalse(watch.off_file().exists())
            # a user who never applied: the watcher started at login just exits
            with mock.patch.object(watch.paths, "settings_file", return_value=Path(tmp) / "none.json"):
                self.assertEqual(watch.run(), 0)

    def test_translations(self):
        # every language file: readable, complete, and its {placeholders} and
        # <markup> match the English (a broken one would crash or garble the app)
        import importlib.util, os
        from unittest import mock
        from cheeselooks import i18n
        spec = importlib.util.spec_from_file_location("update_po", REPO / "tools" / "update-po.py")
        upd = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(upd)
        wanted = set(upd.marked()) | set(upd.built_labels())
        wanted.discard("")
        langs = sorted(p.stem for p in (REPO / "po").glob("*.po"))
        self.assertEqual(langs, ["de", "es", "fr", "it", "nl", "pt_BR", "ru", "sv"])
        for lang in langs:
            table = i18n.read_po(REPO / "po" / f"{lang}.po")
            self.assertEqual(wanted - set(table), set(), f"{lang}: untranslated")
            for msgid, msgstr in table.items():
                self.assertEqual(upd.problems(msgid, msgstr), [], f"{lang}: {msgid[:40]}")
                if "{" in msgid:       # the app's .format() calls work on the translation
                    names = dict.fromkeys(upd.PLACEHOLDER.findall(msgid))
                    msgstr.format(**{n.strip("{}"): "x" for n in names})
        # the language comes from the environment: region and encoding are ignored,
        # pt_BR before pt, and anything without a file (or English) is English
        cases = {"de_DE.UTF-8": "de", "pt_BR.UTF-8": "pt_BR", "fr_CA": "fr", "en_US.UTF-8": "en",
                 "ja_JP.UTF-8": "en", "C": "en"}
        for value, code in cases.items():
            with mock.patch.dict(os.environ, {"LANG": value, "LANGUAGE": "", "LC_ALL": "",
                                              "LC_MESSAGES": "", "THEME_ROLLER_LANG": ""}):
                self.assertEqual(i18n.language(), code, value)
        with mock.patch.dict(os.environ, {"LANGUAGE": "ja:nl:de", "THEME_ROLLER_LANG": ""}):
            self.assertEqual(i18n.language(), "nl")         # the first in LANGUAGE that we have
        # the command line stays English
        saved = i18n._TABLE
        try:
            i18n._TABLE = i18n.read_po(REPO / "po" / "de.po")
            self.assertEqual(i18n._("Apply"), "Anwenden")
            i18n.use_english()
            self.assertEqual(i18n._("Apply"), "Apply")
        finally:
            i18n._TABLE = saved

    def test_missing_style_stands_in(self):
        # xl_cheese renamed his style's folder and name; the theme still named the
        # old one. Preview, Apply and the watcher use the default style instead.
        data = defaults()
        data["style"]["name"] = "xl-Gone"
        style, note = cli.style_or_stand_in(data)
        self.assertEqual(style.name, "xl-Cheeselooks")
        self.assertIn("xl-Gone", note)
        data["global"].update(bg="#2B2B2A", text="#E6E6E6")
        self.assertEqual(cli.style_or_stand_in(data)[0].name, "xl-Cheeselooks-Dark")
        data["style"]["name"] = "xl-Classic"
        style, note = cli.style_or_stand_in(data)            # a style that's there: used, no note
        self.assertEqual((style.name, note), ("xl-Classic", ""))

    def test_selection_stands_out(self):
        # Cobalt: selected rows, icons and text were the accent, about as light as
        # the list behind them. Now darker, away from the list, the window and the
        # sidebar, with white text still reading.
        t = palette.derive("#3D5278", "#5C6E8C", "#E6E6E6")
        for surface in ("base", "bg"):
            self.assertGreaterEqual(palette.contrast(t["select"], t[surface]), 1.5, surface)
        # the sidebar is lighter: the accent already stands out there, and stays
        self.assertEqual(t["sidebar_select"], "#3D5278")
        self.assertGreaterEqual(palette.contrast(t["accent_fg"], t["select"]), 2.6)
        self.assertEqual(t["accent"], "#3D5278")                 # the accent itself is kept
        # a pale accent on a pale theme goes the other way only if its text still reads
        t = palette.derive("#F2F2F0", "#F0F0EE", "#303030")
        self.assertGreaterEqual(palette.contrast(t["accent_fg"], t["select"]), 2.6)
        self.assertGreater(min(palette.contrast(t["select"], t[k]) for k in ("base", "bg", "sidebar")),
                           palette.contrast("#F2F2F0", t["base"]))
        # every built-in theme keeps its selection colors
        for f in sorted((REPO / "data" / "themes").glob("*.json")):
            g = json.loads(f.read_text())["settings"]["global"]
            t = palette.derive(g["accent"], g["bg"], g.get("text", "#303030"))
            self.assertEqual(palette.stand_out(t["select"], (t["base"], t["bg"], t["sidebar"]), t["accent_fg"]),
                             t["select"], f.name)
            if f.name == "09-xl-pigeon.json":
                # the theme this was made for: the list's selection goes darker,
                # the sidebar (lighter) keeps the accent
                self.assertNotEqual(t["select"], t["accent"])
                self.assertEqual(t["sidebar_select"], t["accent"])
            else:
                self.assertEqual(t["sidebar_select"], t["select"], f.name)

    def test_editor_selection_stands_out(self):
        # Cobalt (xl_cheese): a dark blue accent about as light as the blue-grey
        # background. The usual tint barely showed; now the selection goes past
        # the accent, darker, away from the background, and the text still reads.
        t = palette.derive("#3D5278", "#5C6E8C", "#E6E6E6")
        c = editor.colours(t)
        self.assertGreaterEqual(palette.contrast(c["select"], c["bg"]), 1.5)
        self.assertLess(palette.luminance(c["select"]), palette.luminance(t["accent"]))
        self.assertGreaterEqual(palette.contrast(c["select_fg"], c["select"]), 4.5)

    def test_editor_colors(self):
        import xml.etree.ElementTree as ET
        from unittest import mock
        import os
        # every shipped theme: valid XML, and every syntax colour reads on the editor
        for f in sorted((REPO / "data" / "themes").glob("*.json")):
            data = settings.from_dict(json.loads(f.read_text())["settings"])
            t = tokens.build(data, styles.find(data["style"]["name"], [REPO / "styles"]))
            root = ET.fromstring(editor.scheme_xml(t))
            self.assertEqual(root.get("id"), editor.SCHEME_ID)
            c = editor.colours(t)
            for k in ("statement", "type", "constant", "string", "identifier", "preprocessor", "special",
                      "added", "removed", "text"):
                self.assertGreaterEqual(palette.contrast(c[k], c["bg"]), 4.5, f"{f.name}: {k}")
            self.assertGreaterEqual(palette.contrast(c["comment"], c["bg"]), 3.0, f.name)
            self.assertGreaterEqual(palette.contrast(c["line_numbers"], c["gutter"]), 3.0, f.name)
            self.assertGreaterEqual(palette.contrast(c["select"], c["bg"]), 1.2, f.name)
            self.assertGreaterEqual(palette.contrast(c["select_fg"], c["select"]), 4.5, f.name)
        # on: written to every GtkSourceView folder, Xed switched; off: Xed's own back, files gone
        gs = {("org.x.editor.preferences.editor", "scheme"): "classic"}
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.dict(os.environ, {"XDG_DATA_HOME": str(Path(tmp) / "share"),
                                          "XDG_CONFIG_HOME": str(Path(tmp) / "config")}), \
             mock.patch.object(editor.reload, "available", return_value=True), \
             mock.patch.object(editor.reload, "get", side_effect=lambda sc, k: gs.get((sc, k))), \
             mock.patch.object(editor.reload, "set_value", side_effect=lambda sc, k, v: gs.__setitem__((sc, k), v) or True):
            t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
            editor.enable(t)
            self.assertTrue(all(f.exists() for f in editor.scheme_files()))
            self.assertEqual(gs[("org.x.editor.preferences.editor", "scheme")], editor.SCHEME_ID)
            editor.enable(t)                                                   # a second Apply
            editor.disable()
            self.assertEqual(gs[("org.x.editor.preferences.editor", "scheme")], "classic")
            self.assertFalse(any(f.exists() for f in editor.scheme_files()))
            self.assertFalse(editor.active())
        self.assertTrue(settings.DEFAULTS["integration"]["editor_colors"])

    def test_flatpak_access_switch(self):
        from unittest import mock
        calls = []
        with mock.patch.object(cli.flatpak, "available", return_value=True), \
             mock.patch.object(cli.flatpak, "enable", side_effect=lambda: calls.append("on") or []), \
             mock.patch.object(cli.flatpak, "disable", side_effect=lambda: calls.append("off") or True):
            with mock.patch.object(cli.flatpak, "granted", return_value=[]):
                self.assertTrue(cli._flatpak_access(True))            # on, not granted yet: granted
            with mock.patch.object(cli.flatpak, "granted", return_value=list(cli.flatpak.FILESYSTEMS)):
                self.assertEqual(cli._flatpak_access(True), [])       # already granted: nothing to do
            with tempfile.TemporaryDirectory() as tmp:
                rec = Path(tmp) / "flatpak-added"
                with mock.patch.object(cli.flatpak, "added_file", return_value=rec):
                    self.assertEqual(cli._flatpak_access(False), [])  # off, nothing of ours: left alone
                    rec.write_text("~/.themes:ro\n")
                    self.assertTrue(cli._flatpak_access(False))       # off: ours removed
        self.assertEqual(calls, ["on", "off"])
        self.assertTrue(settings.DEFAULTS["integration"]["flatpak_access"])

    def test_libadwaita_full_styling(self):
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        plain = gtk4.block(REPO / "templates", t, css_variables=True)
        full = gtk4.block(REPO / "templates", t, css_variables=True, full=True)
        self.assertNotIn("windowcontrols", plain)                              # off: colours only
        self.assertTrue(full.startswith(plain[:200]))                          # on: the colours, then...
        self.assertIn("windowcontrols", full)                                  # ...our title buttons,
        self.assertIn("toolbarview > .top-bar", full)                          # libadwaita additions
        self.assertIn(f"button:not(.opaque) {{ color: {t['text']}; }}", full)  # readable app-coloured buttons
        self.assertNotIn('url("assets/', full)                                 # pictures beside gtk.css
        names = gtk4.asset_names(full)
        self.assertIn("check-symbolic.svg", names)
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp) / "theme"
            install.build(REPO / "templates", t, theme)
            css = Path(tmp) / "config" / "gtk-4.0" / "gtk.css"
            gtk4.write(css, full)
            gtk4.copy_assets(full, theme, css)
            for n in names:
                self.assertTrue((css.parent / gtk4.ASSETS / n).exists(), n)
            gtk4.remove_assets(css)
            self.assertFalse((css.parent / gtk4.ASSETS).exists())
        self.assertEqual(settings.DEFAULTS["integration"]["libadwaita"], "colors")   # full is opt-in

    def test_every_style_with_every_button_style(self):
        """xl_cheese, 22 Nov: xl-Gummy with the Gargantuan buttons crashed the preview
        (spacing values taken for gradient colours). Every pairing must build."""
        for st in [p.name for p in (REPO / "styles").iterdir() if (p / "style.toml").exists()]:
            for bs in titlebuttons.STYLES:
                d = defaults()
                d["style"]["name"], d["window_borders"]["button_style"] = st, bs
                tokens.build(d, styles.load(REPO / "styles" / st))

    def test_scan_my_apps(self):
        """Scan my apps: an app's kind, read from files, nothing run."""
        from cheeselooks import appscan
        self.assertIn("libc.so.6", appscan.elf_libraries(Path("/bin/ls")))      # a real program's libraries
        self.assertIsNone(appscan.elf_libraries(REPO / "README.md"))           # not a program
        k = appscan.kind_of_libraries
        self.assertEqual(k(["libadwaita-1.so.0", "libgtk-4.so.1"]), appscan.GNOME)
        self.assertEqual(k(["libQt5Widgets.so.5"]), appscan.QT)
        self.assertEqual(k(["libgtk-3.so.0"]), appscan.GTK3)
        self.assertIsNone(k(["libc.so.6"]))
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            scripts = {"adw.py": "gi.require_version('Adw', '1')", "gtk3.py": "gi.require_version('Gtk', '3.0')",
                       "qt.py": "from PyQt5 import QtWidgets", "other.sh": "echo hi"}
            for name, body in scripts.items():
                (t / name).write_text("#!/usr/bin/python3\n" + body + "\n")
            self.assertEqual(appscan.kind_of_script(t / "adw.py"), appscan.GNOME)
            self.assertEqual(appscan.kind_of_script(t / "gtk3.py"), appscan.GTK3)
            self.assertEqual(appscan.kind_of_script(t / "qt.py"), appscan.QT)
            self.assertIsNone(appscan.kind_of_script(t / "other.sh"))
        # xl_cheese's desktop, 22 Nov: Buffet Menu's own copy of an app's entry
        # (in your home folder) starts it through its launcher; the app's real
        # entry underneath still says what it is. Also: pkexec / python3 first.
        from unittest import mock
        import os
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "home" / "applications").mkdir(parents=True)
            (t / "sys" / "applications").mkdir(parents=True)
            app = t / "viewer.py"
            app.write_text("#!/usr/bin/python3\ngi.require_version('Gtk', '3.0')\n")
            launcher = t / "launch-with-menus"
            launcher.write_text("#!/bin/sh\n\"$@\"\n")
            launcher.chmod(0o755)
            (t / "sys" / "applications" / "viewer.desktop").write_text(
                f"[Desktop Entry]\nType=Application\nName=Viewer\nExec=python3 {app} %U\n")
            (t / "home" / "applications" / "viewer.desktop").write_text(
                f"[Desktop Entry]\nType=Application\nName=Viewer\nExec={launcher} viewer %U\n")
            (t / "sys" / "applications" / "admin.desktop").write_text(
                f"[Desktop Entry]\nType=Application\nName=Admin\nExec=pkexec {app}\n")
            with mock.patch.dict(os.environ, {"XDG_DATA_HOME": str(t / "home"), "XDG_DATA_DIRS": str(t / "sys")}):
                kinds = {a.name: a.kind for a in appscan.scan().apps}
            self.assertEqual(kinds["Viewer"], appscan.GTK3)     # past the launcher, from the real entry
            self.assertEqual(kinds["Admin"], appscan.GTK3)      # past pkexec
        # a Python launcher whose GTK is in an installed package (Bluetooth Manager, Onboard...)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "site" / "bluething" / "main").mkdir(parents=True)
            (t / "site" / "bluething" / "main" / "window.py").write_text("gi.require_version('Gtk', '3.0')\n")
            (t / "bluething-manager").write_text("#!/usr/bin/python3\nfrom bluething.main import window\n")
            with mock.patch.object(appscan, "PY_SITES", [t / "site"]):
                self.assertEqual(appscan.kind_of_script(t / "bluething-manager"), appscan.GTK3)
            # setuptools launcher naming its package in quotes (PDF Arranger)
            (t / "site" / "pdf_thing").mkdir()
            (t / "site" / "pdf_thing" / "app.py").write_text("from gi.repository import Gtk\n")
            (t / "pdf-thing").write_text("#!/usr/bin/python3\nimport re, sys\n"
                                         "sys.exit(load_entry_point('pdf-thing==1.0', 'gui_scripts', 'x')())\n")
            # a launcher putting the app's own folder on Python's path (xl-Annotate)
            (t / "share" / "annot").mkdir(parents=True)
            (t / "share" / "annot" / "window.py").write_text("gi.require_version('Gtk', '3.0')\n")
            (t / "annot").write_text(f"#!/usr/bin/python3\nimport sys\nsys.path.insert(0, '{t / 'share'}')\n"
                                     "from annot import window\n")
            # two steps: a shell launcher running a Python launcher (gufw)
            (t / "outer").write_text(f"#!/bin/bash\npkexec {t / 'bluething-manager'} \"$@\"\n")
            with mock.patch.object(appscan, "PY_SITES", [t / "site"]):
                self.assertEqual(appscan.kind_of_script(t / "pdf-thing"), appscan.GTK3)
                self.assertEqual(appscan.kind_of_script(t / "outer"), appscan.GTK3)
            self.assertEqual(appscan.kind_of_script(t / "annot"), appscan.GTK3)
        # xl_cheese's last four, their launchers as on his desktop (22 Nov)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            gtk = "gi.require_version('Gtk', '3.0')\n"
            (t / "share" / "scp").mkdir(parents=True)
            (t / "share" / "scp" / "system-config-printer.py").write_text("#!/usr/bin/python3\nimport config\n")
            (t / "share" / "scp" / "printerproperties.py").write_text(gtk)
            (t / "bin").mkdir()
            (t / "bin" / "printers").write_text(f"#!/bin/sh\nprefix={t}\nexec ${{prefix}}/share/scp/"
                                                "system-config-printer.py \"$@\"\n")
            (t / "lib" / "stick").mkdir(parents=True)
            (t / "lib" / "stick" / "mintstick.py").write_text("#!/usr/bin/python3\n" + gtk)
            (t / "bin" / "stick").write_text(f"#!/bin/sh\nset -e\nDIR={t}/lib/stick\n\n$DIR/mintstick.py \"$@\"\n")
            (t / "libexec" / "warp").mkdir(parents=True)
            for i in range(120):                               # many generated files first, alphabetically
                (t / "libexec" / "warp" / f"a{i:03}_pb2.py").write_text("x = 1\n")
            (t / "libexec" / "warp" / "warpinator.py").write_text(gtk)
            (t / "libexec" / "warp" / "warpinator-launch.py").write_text("#!/usr/bin/python3\nimport os\n")
            (t / "bin" / "warp").write_text(f"#!/bin/sh\nexec {t}/libexec/warp/warpinator-launch.py $@\n")
            (t / "lib" / "xl-shot").mkdir()
            (t / "lib" / "xl-shot" / "annotate.py").write_text(gtk)
            (t / "bin" / "xl-annotate").write_text(
                "#!/usr/bin/python3\nimport os\nimport sys\n_here = os.path.dirname(os.path.realpath(__file__))\n"
                'sys.path.insert(0, os.path.normpath(os.path.join(_here, os.pardir, "lib", "xl-shot")))\n'
                "from annotate import main\n")
            for launcher in ("printers", "stick", "warp", "xl-annotate"):
                self.assertEqual(appscan.kind_of_script(t / "bin" / launcher), appscan.GTK3, launcher)
        c = appscan.classify
        self.assertEqual(c("x", {"Name": "Vim", "Exec": "vim %F", "Terminal": "true"}).kind, appscan.TERMINAL)
        self.assertEqual(c("x", {"Name": "Calc", "Exec": "flatpak run org.gnome.Calculator"}).kind, appscan.FLATPAK)
        self.assertEqual(c("x", {"Name": "Gone", "Exec": "no-such-program-here"}).kind, appscan.UNKNOWN)

    def test_old_integration_switches_carry_over(self):
        """22 Nov: three libadwaita switches became one choice (the GNOME accent
        part of colors), and the watcher's switch went (always on)."""
        cases = (({"libadwaita_colors": True, "libadwaita_full": False}, "colors"),
                 ({"libadwaita_colors": True, "libadwaita_full": True}, "full"),
                 ({"libadwaita_colors": False, "libadwaita_full": True}, "off"),
                 ({"libadwaita_colors": True, "libadwaita_accent": False, "watch_theme": False}, "colors"))
        for old, new in cases:
            data = settings.from_dict({"integration": old})
            self.assertEqual(data["integration"]["libadwaita"], new, old)
            for gone in ("libadwaita_colors", "libadwaita_accent", "libadwaita_full", "watch_theme"):
                self.assertNotIn(gone, data["integration"])
        self.assertEqual(settings.from_dict({"integration": {"libadwaita": "off"}})["integration"]["libadwaita"], "off")

    def test_theme_change_keeps_integration(self):
        mine = defaults()
        mine["integration"].update(libadwaita="full", qt_colors=False)
        theme = themes.load("xl-Classic")
        kept = settings.keep_per_user(theme, mine)
        self.assertEqual(kept["integration"]["libadwaita"], "full")
        self.assertFalse(kept["integration"]["qt_colors"])
        self.assertEqual(kept["global"], theme["global"])                    # the look is the theme's

    def test_theme_watcher(self):
        from unittest import mock
        import os
        self.assertTrue(watch.is_ours("xl-Cheeselooks"))
        self.assertTrue(watch.is_ours(".xl-Cheeselooks-reloading"))          # Apply's reload name
        self.assertFalse(watch.is_ours("Mint-Y"))
        calls = []
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}), \
             mock.patch.object(watch, "set_aside", side_effect=lambda: calls.append("aside") or
                               (watch.set_aside_file().parent.mkdir(parents=True, exist_ok=True),
                                watch.set_aside_file().write_text(""))), \
             mock.patch.object(watch, "restore", side_effect=lambda: calls.append("back") or
                               watch.set_aside_file().unlink()):
            watch._act(None)                         # setting unreadable: nothing to do
            watch._act("xl-Cheeselooks")             # ours, nothing set aside: nothing to do
            watch._act("Mint-Y")                     # away: set aside
            watch._act("Mint-L")                     # still away: once is enough
            watch._act("xl-Cheeselooks")             # back: restored
            with watch.applying():
                watch._act("Mint-Y")                 # Apply running: hands off
            self.assertFalse(watch.lock_file().exists())
            self.assertEqual(calls, ["aside", "back"])
            # the login entry starts the checkout's command
            text = watch.autostart_text()
            self.assertIn("watch", text)
            self.assertIn("X-GNOME-Autostart-enabled=true", text)
            self.assertTrue(str(watch.autostart_file()).startswith(tmp))
        self.assertNotIn("watch_theme", settings.DEFAULTS["integration"])  # always on: no setting

    def test_set_aside_takes_our_colors_out(self):
        from unittest import mock
        import os
        with tempfile.TemporaryDirectory() as tmp:
            css = Path(tmp) / "gtk-4.0" / "gtk.css"
            css.parent.mkdir(parents=True)
            css.write_text("/* mine */\n")
            t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
            gtk4.write(css, gtk4.block(REPO / "templates", t, css_variables=True))
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}), \
                 mock.patch.object(watch.qt, "active", return_value=False), \
                 mock.patch.object(watch.editor, "active", return_value=False):
                watch.set_aside()
                self.assertEqual(css.read_text().strip(), "/* mine */")       # only ours taken out
                self.assertTrue(watch.set_aside_file().exists())

    def test_qt5ct_empty_stylesheet_list(self):
        out = qt.qt5ct_conf("[Interface]\nstylesheets=@Invalid()\n")
        self.assertIn(f"stylesheets={qt.qss_file()}\n", out)                   # qt5ct's "empty" dropped

    def test_folder_icons(self):
        from unittest import mock
        import os
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        c = icons.colours(t, {})
        self.assertEqual(c["folder"], t["accent"])                              # follows the accent
        self.assertGreaterEqual(palette.contrast(c["emblem"], c["folder"]), 3.0)  # the emblem reads
        grey = icons.colours(t, {"folder_color": "#7A7A7A"})
        self.assertEqual(grey["backfolder"], icons.back_shade(t["accent"]))      # a grey front keeps an accent back
        mine = icons.colours(t, {"folder_color": "#336699", "second_color": "#112233"})
        self.assertEqual((mine["folder"], mine["backfolder"]), ("#336699", "#112233"))
        for light in ("#F9C470", "#B8D8EB", "#FFFFFF"):                        # light folders: dark emblem
            self.assertGreaterEqual(palette.contrast(icons.colours(t, {"folder_color": light})["emblem"], light), 3.0)
        svg = (icons.source_dir() / "48" / "folder-music.svg").read_text()
        out = icons.recolour(svg, c)
        for src in icons.SOURCE.values():
            self.assertNotIn(src, out.lower())                                  # every source colour swapped
        gs = {icons.KEY: "Mint-Y-Sand"}
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.dict(os.environ, {"XDG_DATA_HOME": str(Path(tmp) / "share"),
                                          "XDG_CONFIG_HOME": str(Path(tmp) / "config")}), \
             mock.patch.object(icons.paths, "HOME", Path(tmp)), \
             mock.patch.object(icons.reload, "available", return_value=True), \
             mock.patch.object(icons.reload, "get", side_effect=lambda *k: gs.get(k)), \
             mock.patch.object(icons.reload, "set_value", side_effect=lambda *a: gs.__setitem__(a[:2], a[2]) or True):
            old = icons.old_theme_dir()
            old.mkdir(parents=True)                                             # the first version's place
            icons.enable(t, {})
            d = icons.theme_dir()
            self.assertEqual(d, Path(tmp) / ".icons" / icons.THEME)              # beside ~/.themes
            self.assertFalse(old.exists())                                      # the old copy cleared away
            files = [f for f in d.glob("places/*/*.svg") if not f.is_symlink()]
            self.assertEqual(len(files), 128 * 2)                                # every size, and @2x
            nemo = d / "places" / "48" / "nemo.svg"                              # the Files app's icon...
            self.assertTrue(nemo.is_symlink())
            self.assertEqual(nemo.resolve(), (d / "places" / "48" / "folder.svg").resolve())  # ...is the folder
            index = (d / "index.theme").read_text()
            self.assertIn("Inherits=Mint-Y-Sand,Mint-Y,Adwaita,gnome,hicolor", index)  # yours fills in the rest
            self.assertIn("[places/48@2x]\nSize=48\nScale=2", index)
            self.assertTrue((d / "COPYING").exists())                           # CC BY-SA credit travels along
            self.assertEqual(gs[icons.KEY], icons.THEME)
            icons.enable(t, {})                                                 # a second Apply: still yours behind
            self.assertIn("Inherits=Mint-Y-Sand,", (d / "index.theme").read_text())
            icons.disable()
            self.assertEqual(gs[icons.KEY], "Mint-Y-Sand")
            self.assertFalse(d.exists())
        self.assertFalse(settings.DEFAULTS["icons"]["enabled"])                 # off by default
        kept = settings.keep_per_user(themes.load("xl-Classic"), {**defaults(), "icons": {"enabled": True,
                                      "folder_color": "#000000", "second_color": None}})
        self.assertTrue(kept["icons"]["enabled"])                               # the switch stays...
        self.assertIsNone(kept["icons"]["folder_color"])                        # ...the colours are the theme's

    def test_file_dialog_sidebar_follows_list_roundness(self):
        g3, g4 = tokens._lists_css(15, 2, "#ccc")
        self.assertIn("filechooser placessidebar.sidebar list row.sidebar-row", g3)
        self.assertIn("{ margin: 0; border-radius: 0; }", g3.split("filechooser placessidebar")[1])
        self.assertIn(".navigation-sidebar > row, box.sidebar > scrolledwindow list > row { margin: 0; border-radius: 0; }", g4)
        g3, g4 = tokens._lists_css(40, 9, "#ccc")
        self.assertIn("placessidebar row, box.sidebar > scrolledwindow list > row { margin: 1px 6px; border-radius: 9px; }", g3)
        self.assertIn(".navigation-sidebar > row, box.sidebar > scrolledwindow list > row { margin: 1px 6px; border-radius: 9px; }", g4)
        # square sidebar rows: the hover and selected rings keep only their top and bottom lines
        lines = ("inset 0 1px #f00, inset 0 -1px #f00", "inset 0 1px #0f0, inset 0 -1px #0f0")
        rings = ("inset 0 0 0 1px #f00", "inset 0 0 0 1px #0f0")
        g3, _g4 = tokens._lists_css(15, 2, "#ccc", rings, rings, lines)
        self.assertIn("box.sidebar > scrolledwindow list > row:hover:not(:selected) { box-shadow: inset 0 1px #f00, inset 0 -1px #f00; }", g3)
        self.assertIn("stacksidebar row:selected { box-shadow: inset 0 -1px #ccc, inset 0 1px #0f0, inset 0 -1px #0f0; }", g3)
        g3, _g4 = tokens._lists_css(40, 9, "#ccc", rings, rings, lines)       # rounded: the whole ring
        self.assertIn("stacksidebar row:hover:not(:selected) { box-shadow: inset 0 0 0 1px #f00; }", g3)
        self.assertNotIn("box.sidebar > scrolledwindow list > row:hover", g3)
        self.assertGreaterEqual(palette.contrast("#B85A38", icons.back_shade("#B85A38")), 1.6)  # Mint-like folder back

    def test_folder_colors_pin_together(self):
        import types
        from cheeselooks import app
        def window():
            d = defaults()
            d["global"]["accent"] = "#E01B24"
            return types.SimpleNamespace(data=d, syncing=False, after_change=lambda: None)
        w = window()
        app.SettingsWindow.changed(w, ("icons", "folder_color"), "#3584E4")      # a blue front...
        self.assertEqual(w.data["icons"]["second_color"], icons.back_shade("#E01B24"))  # ...the back stays dark red
        w = window()
        app.SettingsWindow.changed(w, ("icons", "second_color"), "#2EC27E")      # a green back...
        self.assertEqual(w.data["icons"]["folder_color"], "#E01B24")            # ...the front stays red

    def test_cinnamon_restarts_only_when_window_borders_change(self):
        """Muffin keeps its copy of the theme's stylesheet: Apply restarts Cinnamon
        by itself, only when what it draws changed (xl_cheese, 21 Nov)."""
        from unittest import mock
        from cheeselooks import paths
        style = styles.load(DEFAULT_STYLE)
        base = defaults()
        table = tokens.build(base, style)
        panel = copy.deepcopy(base)
        panel["panel"]["panel_opacity"] = 40                             # the panel only
        borders = copy.deepcopy(base)
        borders["window_borders"]["border_width"] = 4                    # the window borders
        self.assertEqual(cli.window_border_fingerprint(tokens.build(panel, style)),
                         cli.window_border_fingerprint(table))
        self.assertNotEqual(cli.window_border_fingerprint(tokens.build(borders, style)),
                            cli.window_border_fingerprint(table))
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(paths, "config_dir", lambda: Path(tmp)), \
                mock.patch.object(reload, "available", lambda: True), \
                mock.patch.object(reload, "restart_cinnamon", lambda: "restarted"):
            self.assertEqual(cli._window_borders(table, was_ours=False), [])        # switched to it: loaded fresh
            self.assertEqual(cli._window_borders(table, was_ours=True), [])         # nothing changed
            self.assertEqual(cli._window_borders(tokens.build(panel, style), True), [])
            self.assertEqual(cli._window_borders(tokens.build(borders, style), True), ["restarted"])
            self.assertEqual(cli._window_borders(table, True, force=True), ["restarted"])   # --restart
            (Path(tmp) / "window-borders").unlink()
            self.assertEqual(cli._window_borders(table, was_ours=True), ["restarted"])  # in use, unknown copy

    def test_renamed_or_retired_folder_style_still_opens(self):
        """xl_cheese, 21 Nov: settings saved with "xl-80s" (renamed xl-Rad) stopped
        the app opening. Renamed: the new name; retired (Adwaita): the default."""
        for old, new in (("xl-80s", "xl-rad"), ("adwaita", settings.DEFAULTS["icons"]["style"])):
            data = settings.from_dict({"icons": {"enabled": True, "style": old}})
            self.assertEqual(data["icons"]["style"], new)

    def test_theme_suggests_its_folder_style(self):
        """Until you pick a folder style, a theme suggests its own (xl_cheese: a
        new user picking xl-Sa finds Yaru, in xl-Sa's colours, on the Icons
        tab); once you pick one it's yours. The switch is always yours. Folder
        icons already on from before: treated as chosen, nothing changes."""
        new = settings.from_dict({})
        self.assertFalse(new["icons"]["style_chosen"])
        sa = settings.keep_per_user(themes.load("xl-Sa"), new)
        self.assertEqual((sa["icons"]["enabled"], sa["icons"]["style"], sa["icons"]["folder_color"]),
                         (False, "yaru", "#FF7969"))
        self.assertEqual(settings.keep_per_user(themes.load("xl-Bottoms Up"), sa)["icons"]["style"], "breeze")
        self.assertEqual(settings.keep_per_user(themes.load("Claude"), sa)["icons"]["style"],
                         themes.load("Claude")["icons"]["style"])          # a theme without one: the default
        sa["icons"].update(style="mint-y", style_chosen=True)
        self.assertEqual(settings.keep_per_user(themes.load("xl-Bottoms Up"), sa)["icons"]["style"], "mint-y")
        before = settings.from_dict({"icons": {"enabled": True, "style": "breeze"}})
        self.assertTrue(before["icons"]["style_chosen"])

    def test_icons_survive_a_theme_pick_and_apply(self):
        """xl_cheese, 20 Nov: Icons on, pick Claude Dark, Apply: the switch and
        folder style stay; flipping either afterwards needs an Apply."""
        from cheeselooks import app
        mine = defaults()
        mine["icons"].update(enabled=True, style="breeze", style_chosen=True)  # picked on the Icons tab
        picked = settings.keep_per_user(themes.load("Claude Dark"), mine)      # as the theme list does
        self.assertEqual((picked["icons"]["enabled"], picked["icons"]["style"]), (True, "breeze"))
        self.assertTrue(app._needs_apply(picked, mine))
        with tempfile.TemporaryDirectory() as tmp:                             # Apply saves; the app reopens
            f = Path(tmp) / "settings.json"
            settings.save(picked, f)
            applied = settings.load(f)
        self.assertEqual((applied["icons"]["enabled"], applied["icons"]["style"]), (True, "breeze"))
        self.assertFalse(app._needs_apply(copy.deepcopy(applied), applied))
        for path, value in ((("icons", "enabled"), False), (("icons", "style"), "yaru"),
                            (("integration", "qt_colors"), False)):
            changed = copy.deepcopy(applied)
            changed[path[0]][path[1]] = value
            self.assertTrue(app._needs_apply(changed, applied), path)
            self.assertTrue(app._same(changed, applied), path)                 # but still the same theme

    def test_yaru_folders(self):
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        yaru = {"style": "yaru", "folder_color": "#7A7A7A", "second_color": "#E8795E"}
        c = icons.colours(t, yaru)
        svg = (icons.source_dir("yaru") / "48" / "folder-music.svg").read_text()
        out = icons.recolour(svg, c, "yaru")
        for src in icons.STYLES["yaru"]["source"].values():
            self.assertNotIn(src, out.lower())                                  # every placeholder swapped
        # what you choose is what you see: Yaru's own veils worked backwards
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
        big = icons.recolour((icons.source_dir("yaru") / "256" / "folder.svg").read_text(), c, "yaru")
        loader = GdkPixbuf.PixbufLoader()
        loader.write(big.encode())
        loader.close()
        pb = loader.get_pixbuf()

        def seen(x, y):
            i = y * pb.get_rowstride() + x * pb.get_n_channels()
            return pb.get_pixels()[i:i + 3]
        for (x, y), want in (((176, 144), "#7A7A7A"), ((72, 56), "#E8795E")):   # the front, the back
            for got, w in zip(seen(x, y), palette.to_rgb(want)):
                self.assertLessEqual(abs(got - w), 2, (x, y, want))
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "t"
            n = icons.build(t, yaru, ["Mint-Y"], d)
            self.assertEqual(n, 19 * 5)                                         # 19 icons, 16-256px
            self.assertIn("[places/256]", (d / "index.theme").read_text())
            self.assertIn("Yaru's", (d / "index.theme").read_text())
            self.assertIn("Canonical", (d / "COPYING").read_text())
            nemo = d / "places" / "48" / "nemo.svg"                              # the Files app: the folder
            self.assertEqual(nemo.resolve(), (d / "places" / "48" / "folder.svg").resolve())
            drag = d / "places" / "48" / "folder-drag-accept.svg"                # Yaru's open folder
            self.assertEqual(drag.resolve(), (d / "places" / "48" / "folder-open.svg").resolve())
            self.assertFalse((d / "places" / "48" / "folder-open.svg").is_symlink())  # a real icon, not replaced

    def test_big_baddy_stripes(self):
        """xl-Big Baddy: no racing stripes until you pick a color (unset, they're
        the binder's color, under its white rings, so nothing shows); then that
        color; every placeholder swapped at every size."""
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        off = icons.colours(t, {"style": "xl-big-baddy"})
        self.assertEqual(off["backfolder"], off["folder"])
        on = icons.colours(t, {"style": "xl-big-baddy", "second_color": "#1A1A1A"})
        self.assertEqual(on["backfolder"], "#1A1A1A")
        self.assertEqual(icons.STYLES["xl-big-baddy"]["second_label"], "Racing stripes")
        for size in icons.STYLES["xl-big-baddy"]["sizes"]:
            for f in (icons.source_dir("xl-big-baddy") / str(size)).glob("*.svg"):
                out = icons.recolour(f.read_text(), on, "xl-big-baddy")
                for src in icons.STYLES["xl-big-baddy"]["source"].values():
                    self.assertNotIn(src, out.lower(), f)

    def test_every_style_covers_mint_y(self):
        """Every style draws Mint-Y's places icons (its own, or its folder with
        Mint-Y's picture), at every size: none left to another icon theme."""
        mint = {f.stem for f in (icons.source_dir("mint-y") / "48").glob("*.svg")}
        for style, spec in icons.STYLES.items():
            for size in spec["sizes"]:
                have = {f.stem for f in (icons.source_dir(style) / str(size)).glob("*.svg")}
                have |= {a for a, t in icons.aliases(style).items() if t in have}
                self.assertEqual(mint - have, set(), (style, size))

    def test_breeze_folders(self):
        t = tokens.build(defaults(), styles.load(DEFAULT_STYLE))
        breeze = {"style": "breeze", "folder_color": "#7A7A7A", "second_color": "#E8795E"}
        c = icons.colours(t, breeze)
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
        for size in icons.STYLES["breeze"]["sizes"]:
            for f in (icons.source_dir("breeze") / str(size)).glob("*.svg"):
                out = icons.recolour(f.read_text(), c, "breeze")
                for src in icons.STYLES["breeze"]["source"].values():
                    self.assertNotIn(src, out.lower(), f)                       # every placeholder swapped
        loader = GdkPixbuf.PixbufLoader()
        loader.write(icons.recolour((icons.source_dir("breeze") / "96" / "folder.svg").read_text(), c,
                                    "breeze").encode())
        loader.close()
        pb = loader.get_pixbuf()
        self.assertEqual(pb.get_width(), 96)

        def seen(x, y):
            i = y * pb.get_rowstride() + x * pb.get_n_channels()
            return pb.get_pixels()[i:i + 3]
        for (x, y), want in (((48, 60), "#7A7A7A"), ((15, 20), "#E8795E")):     # the front, the back: exact
            self.assertEqual(tuple(seen(x, y)), palette.to_rgb(want), (x, y))
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "t"
            self.assertEqual(icons.build(t, breeze, ["Mint-Y"], d), 16 * 7)    # 16 icons, 16-96px (16-24 from the 32)
            self.assertIn("Lesser General Public", (d / "COPYING").read_text())
            drag = d / "places" / "48" / "folder-drag-accept.svg"
            self.assertEqual(drag.resolve(), (d / "places" / "48" / "folder-open.svg").resolve())

    def test_theme_stays_itself_with_per_user_settings(self):
        from cheeselooks import app
        theme = themes.load("xl-Cheeselooks")
        mine = settings.keep_per_user(theme, {**theme, "integration": {**theme["integration"], "libadwaita": "full"},
                                              "icons": {**theme["icons"], "enabled": True, "style": "yaru"}})
        self.assertTrue(app._same(mine, theme))                       # still xl-Cheeselooks, not Custom
        mine["global"] = {**mine["global"], "accent": "#123456"}
        self.assertFalse(app._same(mine, theme))                      # a real change: Custom

    def test_unreadable_style_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "b-mine"
            d.mkdir()
            (d / "style.toml").write_text('name = "Mine"\n[edges.sunken]\nrecess = { color = "black", alpha = }\n')
            with self.assertRaises(styles.StyleError) as ctx:
                styles.find("Mine", [Path(tmp)])
            text = " ".join(ctx.exception.problems)
            self.assertIn("can't be read", text)
            self.assertIn("line 3", text)

    def test_thumbnail_follows_the_accent(self):
        from cheeselooks import thumbnail
        blue, orange = thumbnail.render("#3A6FD8"), thumbnail.render("#FA8562")
        if blue is None:
            self.skipTest("no GdkPixbuf")
        self.assertNotEqual(blue, orange)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "theme"
            s = defaults()
            s["global"]["accent"] = "#3A6FD8"
            install.build(REPO / "templates", tokens.build(s, styles.load(DEFAULT_STYLE)), out)
            for part in thumbnail.PARTS:
                self.assertEqual((out / part / "thumbnail.png").read_bytes(), blue)

    def test_starter_style_sheet(self):
        """The starter style sheet is valid as shipped, and with every option
        switched on (except the "instead of" alternatives)."""
        import re
        text = (REPO / "data" / "style-template.toml").read_text().replace("{{name}}", "Starter")
        on = "\n".join(l[1:] if re.match(r"^#(\[|[a-z_]+\s*=)", l) and "instead of" not in l else l
                       for l in text.split("\n"))
        for body in (text, on):
            with tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp) / "Starter"
                d.mkdir()
                (d / "style.toml").write_text(body)
                st = styles.load(d)
                self.assertEqual(st.name, "Starter")
                tokens.build(defaults(), st)

    def test_unfocused_depth(self):
        st = styles.load(DEFAULT_STYLE)
        s = defaults()
        self.assertEqual(s["style"]["unfocused_depth"], 70)
        t = tokens.build(s, st)
        self.assertEqual(palette.scale_shadow("0 1px 2px rgba(0, 0, 0, 0.5)", 0.7), "0 1px 2px rgba(0, 0, 0, 0.35)")
        self.assertEqual(t["bd.w.button.shadow"], palette.scale_shadow(t["w.button.shadow"], 0.7))
        s["style"]["unfocused_depth"] = 0
        self.assertEqual(tokens.build(s, st)["bd.w.button.shadow"], "none")
        out = settings.apply_style_defaults(defaults(), {"unfocused_depth": 40})
        self.assertEqual(out["style"]["unfocused_depth"], 40)

    def test_menu_style(self):
        s = defaults()
        s["global"].update(roundness=40, gradient=60)
        s["panel"]["menu_shape"] = {"follow_global": False, "roundness": 0, "item_roundness": 100}
        st = styles.load(DEFAULT_STYLE)
        t = tokens.build(s, st)
        self.assertEqual(t["menu.r"], "0")                                   # the menu itself
        self.assertEqual(t["menu.item_r"], str(shape.radius(100, 30)))       # the main menu's items
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "theme"
            install.build(REPO / "templates", t, out)
            css = (out / "cinnamon" / "cinnamon.css").read_text()
        # applet and right-click menus: by Menu-item roundness once Menu style
        # is your own (xl_cheese): above 30, rounded and in from the sides
        self.assertIn(f".popup-menu-item {{ border-radius: {t['menu.item_r']}px; }}", css)
        self.assertIn(".popup-menu-content { padding-left: 6px; padding-right: 6px; }", css)
        # following Global: Global roundness, inset from the sides above 30...
        s["panel"]["menu_shape"]["follow_global"] = True
        tg = tokens.build(s, st)
        self.assertIn(f".popup-menu-item {{ border-radius: {tg['r']}px; }}", tg["popup_items.css"])
        self.assertIn(".popup-menu-content { padding-left: 6px; padding-right: 6px; }", tg["popup_items.css"])
        s["global"]["roundness"] = 30                                        # ...square, edge to edge, up to it
        self.assertEqual(tokens.build(s, st)["popup_items.css"], ".popup-menu-item { border-radius: 0px; }")
        s["panel"]["menu_shape"]["follow_global"] = False
        self.assertIn(f".menu-application-button, .menu-category-button, .menu-category-button-greyed {{\n  border-radius: {t['menu.item_r']}px;", css)
        self.assertEqual(t["menu.w.menu_item.hover_top"], tokens.build(s, st)["menu.w.menu_item.hover_top"])
        self.assertEqual(settings.apply_style_defaults(defaults(), {"menu_roundness": 50})["panel"]["menu_shape"]["item_roundness"], 50)

    def test_scrollbar_width(self):
        st = styles.load(DEFAULT_STYLE)
        s = defaults()
        s["details"]["scrollbars"].update(custom=True, mode="classic")
        self.assertEqual(tokens.build(s, st)["scrollbar.width"], "10")        # unset: the mode's own
        s["details"]["scrollbars"]["width"] = 14
        self.assertEqual(tokens.build(s, st)["scrollbar.width"], "14")
        s["details"]["scrollbars"]["mode"] = "overlay"                         # either mode
        self.assertEqual(tokens.build(s, st)["scrollbar.width"], "14")

    def test_button_spacing(self):
        self.assertEqual(titlebuttons.spacing("drawn"), 6)
        self.assertEqual(titlebuttons.spacing("gargantuan-circles"), 0)
        self.assertEqual(titlebuttons.spacing("drawn", {"wb.button_spacing": "2"}), 2)
        for locked in titlebuttons.SPACING_LOCKED:             # made to touch
            self.assertEqual(titlebuttons.spacing(locked, {"wb.button_spacing": "8"}), 0)
        s = defaults()
        s["window_borders"].update(button_style="drawn", button_spacing=2)
        t = tokens.build(s, styles.load(DEFAULT_STYLE))
        self.assertIn("windowcontrols { border-spacing: 2px; }", t["titlebuttons4.css"])

    def test_window_roundness(self):
        st = styles.load(DEFAULT_STYLE)
        s = defaults()
        t = tokens.build(s, st)
        self.assertEqual(t["wb.r"], t["r2"])                       # unset: follows Global
        s["window_borders"]["window_roundness"] = 0
        t = tokens.build(s, st)
        self.assertEqual(t["wb.r"], "0")
        s["window_borders"]["window_roundness"] = 100
        self.assertEqual(tokens.build(s, st)["wb.r"], str(shape.WINDOW_RADIUS_MAX))

    def test_round_bottom_corners(self):
        s = defaults()
        s["window_borders"].update(window_roundness=50, round_bottom=True)
        if not tokens.ROUND_BOTTOM_READY:                         # on the back burner: ignored
            self.assertEqual(tokens.build(s, styles.load(DEFAULT_STYLE))["wb.r_bottom"], "0")
        ready, tokens.ROUND_BOTTOM_READY = tokens.ROUND_BOTTOM_READY, True
        self.addCleanup(setattr, tokens, "ROUND_BOTTOM_READY", ready)
        st = styles.load(DEFAULT_STYLE)
        s = defaults()
        s["window_borders"]["window_roundness"] = 50
        t = tokens.build(s, st)
        self.assertEqual(t["wb.r_bottom"], "0")                    # off by default: square
        s["window_borders"]["round_bottom"] = True
        t = tokens.build(s, st)
        self.assertEqual(t["wb.r_bottom"], t["wb.r"])
        with tempfile.TemporaryDirectory() as tmp:
            install.build(REPO / "templates", t, Path(tmp) / "theme")
            css4 = (Path(tmp) / "theme" / "gtk-4.0" / "xl.css").read_text()
            css3 = (Path(tmp) / "theme" / "gtk-3.0" / "xl.css").read_text()
        r = t["wb.r"]
        self.assertIn(f"border-radius: {r}px {r}px {r}px {r}px;", css4)
        self.assertIn(f"border-bottom-left-radius: {r}px;", css3)
        self.assertIn("window.csd evview", css3)
        self.assertIn("window.csd actionbar > revealer > box", css4)
        self.assertNotIn("treeview", t["wb.bottom3.css"])           # Nemo's sidebar rows
        s["window_borders"]["round_bottom"] = False
        self.assertEqual(tokens.build(s, st)["wb.bottom3.css"], "")

    def test_title_button_colors(self):
        base = styles.load(DEFAULT_STYLE)
        s = defaults()
        s["window_borders"].update(separate_colors=True, title_bar="#5B7FB5", title_text="#FFFFFF",
                                   button_style="drawn")
        plain = tokens.build(s, base)
        self.assertEqual(plain["tbtn.color"], "")
        grey = styles.Style(**{**base.__dict__, "title_buttons": {"color": "#C0C0C0", "close_hover": "hover"}})
        t = tokens.build(s, grey)
        self.assertEqual(t["tbtn.color"], "#C0C0C0")
        self.assertTrue(t["tbtn.hover_color"] and t["tbtn.pressed_color"])     # follow the face
        f = titlebuttons.faces("drawn", t)
        self.assertEqual(f[("minimize", "rest")].glyph, t["tbtn.color_fg"])
        self.assertLess(palette.luminance(f[("minimize", "rest")].glyph), 0.2)  # dark glyph on grey, not white
        self.assertEqual(f[("close", "hover")], f[("minimize", "hover")])      # close hovers like the others
        red = styles.Style(**{**base.__dict__, "title_buttons": {"close_hover": "#CC3333"}})
        t = tokens.build(s, red)
        for style in ("drawn", "flat", "unpretentious", "claude"):
            self.assertEqual(titlebuttons.faces(style, t)[("close", "hover")].top,
                             t["tbtn.close_hover_top"], style)
        errors, warns = styles.check({"name": "N", "title_buttons": {"color": "nope", "shine": 1}})
        self.assertTrue(any("title_buttons.color" in e for e in errors))
        self.assertTrue(any("title_buttons.shine" in w for w in warns))

    def test_include(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "a.part").write_text("A {{accent}}")
            (tmp / "x.css.tmpl").write_text('top\n{{include "a.part"}}\n')
            out = tmp / "out"
            render.render_tree(tmp, out, {"accent": "#FA8562"})
            self.assertEqual((out / "x.css").read_text(), "top\nA #FA8562\n")
            self.assertFalse((out / "a.part").exists())

    def test_failed_render_leaves_theme_untouched(self):
        st = styles.load(DEFAULT_STYLE)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            theme, good = tmp / "xl-Cheeselooks", tmp / "good"
            install.install(REPO / "templates", tokens.build(defaults(), st), theme, good)
            before = (theme / "index.theme").read_text()
            bad_templates = tmp / "bad"
            bad_templates.mkdir()
            (bad_templates / "index.theme.tmpl").write_text("{{does_not_exist}}")
            with self.assertRaises(render.TemplateError):
                install.install(bad_templates, {}, theme, good)
            self.assertEqual((theme / "index.theme").read_text(), before)
            self.assertFalse((tmp / ".xl-Cheeselooks.new").exists())


class EyedropperTest(unittest.TestCase):
    def test_colors(self):
        from cheeselooks import eyedropper
        self.assertEqual(eyedropper.to_hex(1.0, 0.5, 0.0), "#ff8000")
        self.assertEqual(eyedropper.to_hex(-0.1, 1.2, 0.0706), "#00ff12")
        self.assertEqual(eyedropper._color_of({"color": (0, 0, 1.0)}), "#0000ff")
        self.assertIsNone(eyedropper._color_of({}))


class XfceTest(unittest.TestCase):
    """XFCE support: xfconf settings, the panel and the Whisker menu."""

    def test_xfce_keys(self):
        keys = reload.theme_keys(desktop.XFCE)
        self.assertEqual([(s, k, part) for s, k, _f, part in keys],
                         [("xfconf:xsettings", "/Net/ThemeName", "gtk-3.0"),
                          ("xfconf:xfwm4", "/general/theme", "xfwm4")])      # title bars: once there's an xfwm4/
        self.assertEqual(desktop.key("icon_theme", desktop.XFCE), ("xfconf:xsettings", "/Net/IconThemeName"))
        # xfwm4's layout: Apply writes ours once the theme has an xfwm4/ folder
        # (xl_cheese: buttons on the left stayed on the right)
        self.assertEqual(desktop.key("button_layout", desktop.XFCE), ("xfconf:xfwm4", "/general/button_layout"))
        from unittest import mock
        table = {"wb.button_layout": ":minimize,maximize,close", "xfwm.button_layout": "CHM|"}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(reload, "DESKTOP", desktop.XFCE):
            self.assertIsNone(cli._button_layout(table, Path(d)))           # no xfwm4/ yet: yours stays
            (Path(d) / "xfwm4").mkdir()
            self.assertEqual(cli._button_layout(table, Path(d)), "CHM|")

    def test_xfconf_get_set_reset(self):
        from unittest import mock
        calls = []

        def run(args):
            calls.append(args)
            return None if "-s" in args and "-n" not in args else "x"   # not there yet: created
        with mock.patch.object(reload, "_command", run):
            reload.get("xfconf:xsettings", "/Net/ThemeName")
            reload.set_value("xfconf:xsettings", "/Gtk/OverlayScrolling", "false")
            reload._run("reset", "xfconf:xsettings", "/Net/ThemeName")
            reload.set_value("org.mate.interface", "gtk-theme", "X")
        self.assertEqual(calls[0], ["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName"])
        self.assertEqual(calls[2], ["xfconf-query", "-c", "xsettings", "-p", "/Gtk/OverlayScrolling",
                                    "-n", "-t", "bool", "-s", "false"])
        self.assertEqual(calls[3][-1], "-r")
        self.assertEqual(calls[4], ["gsettings", "set", "org.mate.interface", "gtk-theme", "X"])

    def test_xfce_panel_heights_and_whisker(self):
        from unittest import mock
        listing = "/panels/panel-1/size\n/panels/panel-2/size\n/plugins/plugin-1\n"
        values = {"/panels/panel-1/size": "30", "/panels/panel-2/size": "48"}
        sets = []
        with mock.patch.object(reload, "DESKTOP", desktop.XFCE), \
                mock.patch.object(reload, "available", return_value=True), \
                mock.patch.object(reload, "_command", lambda args: listing if "-l" in args else
                                  "/plugins/plugin-1    whiskermenu\n/plugins/plugin-2    clock" if "-lv" in args
                                  else None), \
                mock.patch.object(reload, "_run", lambda verb, ch, prop, *r: values.get(prop)), \
                mock.patch.object(reload, "set_value", lambda *a: sets.append(a) or True):
            self.assertEqual(reload.panel_heights_raw(), "['1:30', '2:48']")
            reload.set_panel_height(40, "['1:30', '2:48']")
            self.assertEqual(sets, [("xfconf:xfce4-panel", "/panels/panel-1/size", "40"),
                                    ("xfconf:xfce4-panel", "/panels/panel-2/size", "40")])
        with mock.patch.object(reload, "DESKTOP", desktop.XFCE), \
                mock.patch.object(reload, "available", return_value=True), \
                mock.patch.object(reload, "_command", lambda args: "/plugins/plugin-1    whiskermenu\n"
                                  "/plugins/plugin-2    clock\n"), \
                mock.patch.object(reload, "_run", lambda *a: None):
            self.assertEqual(reload.whisker_opacities_raw(), "['1:100']")    # unset: Whisker's 100
        # a rounded menu stays below 100: Whisker's corners are see-through only there
        data = defaults()
        data["panel"]["menu_opacity"] = 100
        self.assertEqual(cli.whisker_opacity(data, {"menu.r2": "6"}), 99)
        self.assertEqual(cli.whisker_opacity(data, {"menu.r2": "0"}), 100)
        data["panel"]["menu_opacity"] = 80
        self.assertEqual(cli.whisker_opacity(data, {"menu.r2": "6"}), 80)

    def test_xfce_panel_css(self):
        t = tokens.build(defaults(), styles.load(REPO / "styles" / "xl-Gummy"))
        css = t["xfce_panel.css"]
        self.assertIn(".xfce4-panel.panel .tasklist button:checked", css)
        self.assertIn(".xfce4-panel.panel button:hover", css)
        # the bar paints once: embedded plugins (Whisker, the tray) paint it again
        self.assertIn(".xfce4-panel.panel, #XfcePanelWindowWrapper {\n  background-color: transparent; }", css)
        # window buttons come after the others, so their rules win
        self.assertLess(css.index(".xfce4-panel.panel button:hover"), css.index(".tasklist button:hover"))
        self.assertIn("#whiskermenu-window {", css)
        self.assertIn("border-radius: " + t["menu.r2"] + "px", css.split("#whiskermenu-window {")[1])
        # the panel's popup menus take Menu roundness, as Cinnamon's applet menus
        self.assertIn(".xfce4-panel.panel .csd menu", css)
        self.assertIn("border-radius: " + t["menu.r2"] + "px", css.split(".xfce4-panel.panel .csd menu")[1])
        self.assertIn(".mate-panel-menu-bar.csd menu", t["mate_panel.css"])
        # their items by Menu-item roundness: square and edge to edge up to 30,
        # with room at the menu's ends so a hover's corners stay inside the
        # menu's (xl_cheese); rounded and 6px in from the sides above
        self.assertEqual(shape.menu_end_padding(14, 0, 0), 14)       # square, edge to edge: the whole radius
        self.assertEqual(shape.menu_end_padding(14, 9, 6), 0)
        self.assertEqual(shape.menu_end_padding(4, 9, 6), 0)
        data = settings.from_dict(defaults())
        data["global"]["roundness"] = 0
        data["panel"]["menu_shape"].update(follow_global=False, roundness=90, item_roundness=0)
        t2 = tokens.build(data, styles.load(DEFAULT_STYLE))
        r = t2["menu.r2"]
        self.assertIn(f".xfce4-panel.panel .csd menu {{\n  padding: {r}px 0px; }}", t2["xfce_panel.css"])
        self.assertIn(".xfce4-panel.panel .csd menu menuitem {\n  border-radius: 0px; }", t2["xfce_panel.css"])
        self.assertIn(".xapp-status-icon-menu-window menu menuitem {\n  border-radius: 0px; }", t2["xapp_menus.css"])
        self.assertIn(f"padding-top: {r}px", t2["popup_items.css"])                # Cinnamon's applet menus too
        self.assertNotIn("padding-left", t2["popup_items.css"])
        data["panel"]["menu_shape"]["item_roundness"] = 60                          # above 30: rounded, in from the sides
        t2 = tokens.build(data, styles.load(DEFAULT_STYLE))
        self.assertIn(f"border-radius: {t2['menu.item_r']}px; }}", t2["xapp_menus.css"])
        self.assertIn("padding: 4px 6px; }", t2["xapp_menus.css"])
        xl = (paths.templates_dir() / "gtk-3.0" / "xl.css.tmpl").read_text()
        self.assertIn(".xapp-status-icon-menu-window menu {\n  margin: 0;\n  border-radius: {{menu.r2}}px; }", xl)
        self.assertIn("window:not(.csd) > calendar {\n  border-radius: 0; }", xl)
        # the edge is the inner frame's border, rounded with the window
        frame = css.split("#whiskermenu-window > frame > border {")[1].split("}")[0]
        self.assertIn("border-radius: " + t["menu.r2"] + "px", frame)
        self.assertIn(t["menu.border"], frame)
        self.assertIn("{{xfce_panel.css}}", (paths.templates_dir() / "gtk-3.0" / "xl.css.tmpl").read_text())

    def test_revert_brings_back_the_icon_theme(self):
        from unittest import mock
        # desktop.json from an Apply that read the desktop after the icon theme
        # was already ours: no icon entry; the Icons tab's "previous" fills it in
        with tempfile.TemporaryDirectory() as tmp:
            last_good = Path(tmp)
            (last_good / cli.DESKTOP_FILE).write_text(json.dumps({"xfconf:xsettings /Net/ThemeName": "Mint-Y"}))
            sets = []
            with mock.patch.object(icons, "KEY", ("xfconf:xsettings", "/Net/IconThemeName")), \
                    mock.patch.object(icons, "_load_state", return_value={"previous": "Mint-Y-Aqua"}), \
                    mock.patch.object(reload, "available", return_value=True), \
                    mock.patch.object(reload, "get", return_value="Theme-Roller"), \
                    mock.patch.object(reload, "set_value", lambda *a: sets.append(a) or True), \
                    mock.patch.object(watch, "set_aside", return_value=[]), \
                    mock.patch.object(cli, "_restore_panel_height", return_value=[]):
                cli._back_to_desktop(last_good)
            self.assertIn(("xfconf:xsettings", "/Net/IconThemeName", "Mint-Y-Aqua"), sets)
            self.assertIn(("xfconf:xsettings", "/Net/ThemeName", "Mint-Y"), sets)

    def test_revert_rebuilds_the_folder_icons(self):
        from unittest import mock
        # back to the previous Theme Roller theme: its folder colours too
        called = []
        with mock.patch.object(cli, "_back_to_desktop", return_value=None), \
                mock.patch.object(cli, "_restore_panel_height", return_value=[]), \
                mock.patch.object(install, "revert", return_value=defaults()), \
                mock.patch.object(settings, "save"), \
                mock.patch.object(cli, "_libadwaita", return_value=[]), \
                mock.patch.object(cli, "_icons", lambda data, table: called.append(table["accent"]) or []), \
                mock.patch.object(reload, "apply", return_value=[]), \
                mock.patch.object(reload, "available", return_value=False):
            cli.revert_desktop()
        self.assertEqual(len(called), 1)

    def test_xfce_watcher_monitors_xfconf(self):
        from unittest import mock
        with mock.patch.object(watch, "SCHEMA", "xfconf:xsettings"), mock.patch.object(watch, "KEY", "/Net/ThemeName"):
            self.assertEqual(watch._monitor_command(),
                             ["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-m"])
        with mock.patch.object(watch, "SCHEMA", "org.mate.interface"), mock.patch.object(watch, "KEY", "gtk-theme"):
            self.assertEqual(watch._monitor_command()[:2], ["gsettings", "monitor"])

    def test_xfce_overlay_unset_is_on(self):
        from unittest import mock
        with mock.patch.object(reload, "DESKTOP", desktop.XFCE), \
                mock.patch.object(reload, "OVERLAY_KEY", ("xfconf:xsettings", "/Gtk/OverlayScrolling")), \
                mock.patch.object(reload, "available", return_value=True), \
                mock.patch.object(reload, "get", return_value=None):
            self.assertTrue(reload.overlay_scrollbars())


class MateTest(unittest.TestCase):
    """MATE support: the desktop's keys, files changed in place, the panel."""

    def test_desktop_detected(self):
        from unittest import mock
        for value, want in (("MATE", "mate"), ("X-Cinnamon", "cinnamon"), ("", "cinnamon"),
                            ("ubuntu:GNOME", "cinnamon"), ("XFCE", "xfce")):
            with mock.patch.dict("os.environ", {"XDG_CURRENT_DESKTOP": value, "THEME_ROLLER_DESKTOP": ""}):
                self.assertEqual(desktop.current(), want, value)
        with mock.patch.dict("os.environ", {"XDG_CURRENT_DESKTOP": "X-Cinnamon", "THEME_ROLLER_DESKTOP": "mate"}):
            self.assertEqual(desktop.current(), "mate")

    def test_mate_keys(self):
        keys = reload.theme_keys("mate")
        self.assertEqual([(s, k) for s, k, _f, _p in keys],
                         [("org.mate.interface", "gtk-theme"), ("org.mate.Marco.general", "theme")])
        self.assertEqual(desktop.key("icon_theme", "mate"), ("org.mate.interface", "icon-theme"))
        # Cinnamon's are as they were
        self.assertEqual([(s, k) for s, k, _f, _p in reload.theme_keys("cinnamon")],
                         [("org.cinnamon.theme", "name"), ("org.cinnamon.desktop.interface", "gtk-theme"),
                          ("org.cinnamon.desktop.wm.preferences", "theme")])

    def test_caja_sidebar_takes_the_sidebar_rules(self):
        # Caja's side pane list has no .sidebar class: name it in the sidebar's
        # colour, hover and selection rules (MATE's Mint themes give it no hover)
        css = (paths.templates_dir() / "gtk-3.0" / "xl.css.tmpl").read_text()
        caja = ".caja-navigation-window .caja-side-pane treeview.view"
        for state, token in (("", "{{sidebar}}"), (":hover:not(:selected)", "{{sidebar_hover}}"),
                             (":selected", "{{sidebar_select}}")):
            at = css.index(caja + state + (" {" if state != ":selected" else ","))
            self.assertIn(token, css[at:css.index("; }", at)], state)   # the rule it opens or joins

    def test_mate_overlay_scrollbars_wait_for_login(self):
        from unittest import mock
        sets = []
        with mock.patch.object(reload, "DESKTOP", "mate"), \
             mock.patch.object(reload, "OVERLAY_KEY", ("org.mate.interface", "gtk-overlay-scrolling")), \
             mock.patch.object(reload, "available", return_value=True), \
             mock.patch.object(reload, "get", return_value="false"), \
             mock.patch.object(reload, "set_value", side_effect=lambda *a: sets.append(a) or True):
            line = reload.set_overlay_scrollbars(True)
        self.assertEqual(sets, [("org.mate.interface", "gtk-overlay-scrolling", "true")])
        self.assertIn("log out and back in", line)

    def test_sync_into_changes_files_in_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            src, dst = tmp / "src", tmp / "dst"
            (src / "gtk-3.0").mkdir(parents=True)
            (src / "gtk-3.0" / "gtk.css").write_text("new")
            (src / "index.theme").write_text("same")
            (src / "link").symlink_to("index.theme")
            (dst / "gtk-3.0").mkdir(parents=True)
            (dst / "gtk-3.0" / "gtk.css").write_text("old")
            (dst / "index.theme").write_text("same")
            (dst / "stale").mkdir()
            (dst / "stale" / "x").write_text("x")
            folder, css = (dst / "gtk-3.0").stat().st_ino, (dst / "gtk-3.0" / "gtk.css").stat().st_ino
            install.sync_into(src, dst)
            self.assertEqual((dst / "gtk-3.0" / "gtk.css").read_text(), "new")
            self.assertEqual((dst / "gtk-3.0").stat().st_ino, folder)              # the folder stayed
            self.assertEqual((dst / "gtk-3.0" / "gtk.css").stat().st_ino, css)     # rewritten, not replaced
            self.assertFalse((dst / "stale").exists())
            self.assertTrue((dst / "link").is_symlink())

    def test_mate_install_keeps_the_folder_and_stages_elsewhere(self):
        from unittest import mock
        st = styles.load(DEFAULT_STYLE)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(reload, "USE_SWAP", False):
            tmp = Path(tmp)
            theme, good = tmp / "themes" / "Theme-Roller", tmp / "cache" / "last-good"
            install.install(REPO / "templates", tokens.build(defaults(), st), theme, good)
            ino = theme.stat().st_ino
            install.install(REPO / "templates", tokens.build(defaults(), st), theme, good)
            self.assertEqual(theme.stat().st_ino, ino)
            self.assertEqual(sorted(p.name for p in theme.parent.iterdir()), ["Theme-Roller"])
            self.assertTrue((good / "theme" / "index.theme").is_file())

    def test_index_theme_names_our_icons_when_used(self):
        st = styles.load(DEFAULT_STYLE)
        data = defaults()
        self.assertEqual(tokens.build(data, st)["icon_theme"], "Mint-Y")
        data["icons"]["enabled"] = True
        self.assertEqual(tokens.build(data, st)["icon_theme"], tokens.THEME_NAME)

    def test_mate_panel_css(self):
        gummy = tokens.build(defaults(), styles.load(REPO / "styles" / "xl-Gummy"))
        css = gummy["mate_panel.css"]
        self.assertIn(".mate-panel-menu-bar #tasklist-button:checked", css)
        # GTK draws the style's whole shape: xl-Gummy's glass has a step (two stops at 50%)
        face = css.split(".mate-panel-menu-bar #tasklist-button,")[1].split("background-image:")[1].split(";")[0]
        self.assertEqual(face.count("50%"), 2, face)
        bottoms = tokens.build(defaults(), styles.load(REPO / "styles" / "xl-Bottoms-Up"))["mate_panel.css"]
        bar = bottoms.split("background-image:")[1].split(";")[0]
        self.assertEqual(bar.count("rgba("), 4, bar)          # the inverted bar's four stops, see-through
        # the bar takes the style's shape too (xl_cheese: Gummy's bar was two stops)
        gummy_bar = css.split("background-image:")[1].split(";")[0]
        self.assertEqual(gummy_bar.count("50%"), 2, gummy_bar)
        # hover keeps the 1px border: the base theme's "border: none" shifted the panel
        hover = css.split(".mate-panel-menu-bar button:not(#tasklist-button):hover,")[1].split("}")[0]
        self.assertIn("border: 1px solid", hover)
        # embedded applets paint the bar once (the gradient), not colour and gradient
        self.assertIn("#PanelPlug {\n  background-color: transparent; }", css)
        # the gap is the style's spacing, as on Cinnamon; libwnck ignores CSS
        # margins, so it's a transparent border, split over the two sides
        self.assertIn("border-width: 0 1px 0 1px;", css)               # Gummy: 2px
        cheese = tokens.build(defaults(), styles.load(REPO / "styles" / "xl-Cheeselooks"))["mate_panel.css"]
        self.assertIn("border-width: 0 2px 0 1px;", cheese)            # 3px
        # no outer shadows on window list buttons: they'd land out in the gap
        for rule in css.split("#tasklist-button")[1:4]:
            shadow = rule.split("box-shadow:")[1].split(";")[0] if "box-shadow:" in rule.split("}")[0] else ""
            self.assertNotRegex(shadow, r"(^|, )-?\d+px -?\d+px \d+(px)? rgba")
        # Mint's menu on MATE: the menu-item roundness, and the panel's menu
        # colours with button hovers (xl_cheese: it kept Global's colours)
        mint = css.split("#mintmenu button {")[1].split("}")[0]
        self.assertIn("border-radius: " + gummy["menu.item_r"] + "px;", mint)
        self.assertIn(f"#mintmenu {{\n  color: {gummy['menu.text']};\n  background-color: {gummy['menu.menu_bg']};", css)
        hover = css.split("#mintmenu button:hover, #mintmenu button.flat:hover {")[1].split("}")[0]
        self.assertIn(f"background-color: {gummy['menu.w.button.hover_color']};", hover)
        # MATE's window list keeps one row on a tall panel: libwnck stacks as
        # many rows as the height holds its buttons' minimum (xl_cheese)
        tall = tokens.build(defaults(), styles.load(REPO / "styles" / "xl-Gummy"), panel_height=60)
        self.assertIn("  padding: 0 4px;\n  min-height: 31px;\n", tall["mate_panel.css"].split("#tasklist-button {")[1].split("}")[0] + "\n")
        self.assertNotIn("min-height: 31px", tall["xfce_panel.css"])      # XFCE has its own rows setting
        # the panel's popup menus too, as Cinnamon's applet menus
        self.assertIn(f".mate-panel-menu-bar menu,\n.mate-panel-menu-bar.popup menu,", css)
        self.assertIn(f"background-color: {gummy['menu.w.menu_item.hover_color']};", css.split(".popup menu menuitem:hover {")[1])
        self.assertNotIn("margin:", css.split("#tasklist-button {")[1].split("}")[0])
        # the focused window's marker: Gummy's glow, Classic's line, on top of the border
        checked = css.split(".mate-panel-menu-bar #tasklist-button:checked,")[1].split("}")[0]
        self.assertRegex(checked, r"box-shadow: inset 0 0 0 1px #\w+, inset 0 -\d+px \d+px -\d+px rgba")
        classic = tokens.build(defaults(), styles.load(REPO / "styles" / "xl-Classic"))["mate_panel.css"]
        checked = classic.split(".mate-panel-menu-bar #tasklist-button:checked,")[1].split("}")[0]
        self.assertIn(", inset 0 -3px 0 0 ", checked)

    def test_mate_panel_heights(self):
        from unittest import mock
        # MATE keeps each panel's size apart; the app speaks Cinnamon's "id:height" list
        sets = []
        with mock.patch.object(reload, "DESKTOP", desktop.MATE), \
                mock.patch.object(reload, "set_value", lambda *a: sets.append(a) or True):
            self.assertEqual(reload.set_panel_height(48, "['top:24', 'bottom:40']"), "panel height set to 48px")
            self.assertEqual([(a[0].split("/")[-2], a[2]) for a in sets], [("top", "48"), ("bottom", "48")])
            sets.clear()
            reload.restore_panel_heights("['top:24', 'bottom:40']")
            self.assertEqual(sets[0], ("org.mate.panel.toplevel:/org/mate/panel/toplevels/top/", "size", "24"))
        with mock.patch.object(reload, "DESKTOP", desktop.CINNAMON), \
                mock.patch.object(reload, "set_value", lambda *a: sets.append(a) or True):
            sets.clear()
            reload.set_panel_height(40, "['1:30', '2:24']")
            self.assertEqual(sets, [("org.cinnamon", "panels-height", "['1:40', '2:40']")])

    def test_gtk2_gtkrc_for_mate_appearance(self):
        # MATE's Appearance before 1.28.2 counts a GTK theme only with gtk-2.0/gtkrc
        with tempfile.TemporaryDirectory() as tmp:
            for style, base in (("xl-Cheeselooks", "Mint-Y"),):
                out = Path(tmp) / style
                install.build(REPO / "templates", tokens.build(defaults(), styles.load(REPO / "styles" / style)), out)
                rc = (out / "gtk-2.0" / "gtkrc").read_text()
                self.assertIn(f'include "/usr/share/themes/{base}/gtk-2.0/gtkrc"', rc)


if __name__ == "__main__":
    unittest.main()
