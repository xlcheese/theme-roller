# Theme Roller на русском: помогите проверить перевод

Theme Roller — бесплатная программа для оформления рабочего стола Cinnamon в Linux Mint. Русский перевод сделан без носителя языка. Если что-то звучит неправильно, коряво или неестественно, пожалуйста, сообщите нам. Даже десять минут очень помогут.

- **С программой:** если ваш Mint на русском, установите Theme Roller ([скачать](https://github.com/xlcheese/theme-roller/releases/latest)) и пройдитесь по вкладкам.
- **Без установки:** просто прочитайте таблицу ниже.
- **Как ответить:** в сообщении, где вы нашли эту страницу, или на GitHub: номер и ваш вариант, например «#94: … вместо …».

> Пожалуйста, сохраняйте: слова в `{фигурных скобках}` без изменений, разметку вроде `<b>`; короткие подписи (✂) должны оставаться короткими, иначе окно станет шире; названия Theme Roller, Cinnamon, GNOME, Flatpak и Qt не переводятся.

![Theme Roller](images/ru.png)

| № | Английский | Русский |
|---:|---|---|
| 1 ✂ | Global | Общее |
| 2 ✂ | Panel & Menu | Панель и меню |
| 3 ✂ | Theme | Тема |
| 4 ✂ | Terminal | Терминал |
| 5 ✂ | Window Borders | Рамки окон |
| 6 ✂ | Details | Детали |
| 7 ✂ | Icons | Значки |
| 8 ✂ | Integration | Интеграция |
| 9 ✂ | About | О программе |
| 10 ✂ | Documentation | Документация |
| 11 ✂ | Import & Export | Импорт и экспорт |
| 12 | Folders recolored: the folder color (the front) follows your accent, and the second color (the back) a darker shade of it. Choose either and both keep their colors from then on; Reset Icons follows the theme again. Every other icon stays as in your current icon theme. Apply to use them. | Папки перекрашены: цвет папки (передняя часть) следует за акцентным цветом, а второй цвет (задняя часть) — за его более тёмным оттенком. Выберите любой из них, и оба сохранят свои цвета; «Сбросить: Значки» снова следует теме. Все остальные значки остаются как в вашей текущей теме значков. Нажмите «Применить», чтобы использовать их. |
| 13 ✂ | Themes and styles | Темы и стили |
| 14 | A <b>theme</b> is your colors and settings: everything on these tabs. A <b>style</b> is how things are drawn: edges, hovers, tabs and panel buttons. Any theme can use any style. Everything shows in the preview first; nothing changes on your desktop until you click <b>Apply</b>, and <b>Revert</b> puts your previous theme back. | <b>Тема</b> — это ваши цвета и настройки: всё на этих вкладках. <b>Стиль</b> — это то, как всё рисуется: края, наведение, вкладки и кнопки панели. Любая тема может использовать любой стиль. Всё сначала видно в предпросмотре; на рабочем столе ничего не меняется, пока вы не нажмёте <b>Применить</b>, а <b>Вернуть</b> возвращает предыдущую тему. |
| 15 | Start from a built-in theme, one shared by someone else, or one of your own. Change anything and it becomes <b>Custom</b>; <b>Save Theme…</b> keeps your changes under a name. Your own themes can be duplicated, renamed and deleted. | Начните со встроенной темы, темы, которой с вами поделились, или своей. Измените что угодно, и она станет <b>Своей</b>; <b>Сохранить…</b> сохраняет изменения под именем. Свои темы можно дублировать, переименовывать и удалять. |
| 16 | Three colors make a complete light or dark theme: accent, background and text. Then the shape of everything: Size, Roundness, Gradient, and how hovers fade. <b>Colors from</b> picks an accent from your wallpaper or any picture. | Три цвета дают полную светлую или тёмную тему: акцент, фон и текст. Затем форма всего: Размер, Скругление, Градиент и то, как проявляется и гаснет наведение. <b>Цвета из</b> берёт акцентный цвет с обоев или из любой картинки. |
| 17 | Pick how things are drawn, and set its Depth (how strong edges and shadows are) and Unfocused depth (how much of that unfocused windows keep). You can also make your own: a style is one style.toml file, in ~/.local/share/theme-roller/styles/&lt;name&gt;/. <b>Create a starter style…</b> makes one with every option explained: the essentials are on, the rest switched off with a #, each with a short note. Edit it, then pick it on the Style tab. <b>Check a style sheet for issues…</b> tells you if anything in it needs fixing. | Выберите, как всё рисуется, и настройте Глубину (насколько сильны края и тени) и Глубину без фокуса (сколько от этого сохраняют неактивные окна). Можно создать и свой стиль: это один файл style.toml в ~/.local/share/theme-roller/styles/&lt;имя&gt;/. <b>Создать начальный стиль…</b> создаёт стиль, где объяснена каждая настройка: основное включено, остальное отключено знаком #, у каждой — короткая заметка. Отредактируйте его, затем выберите на вкладке Стиль. <b>Проверить файл стиля…</b> скажет, нужно ли в нём что-то исправить. |
| 18 ✂ | Panel &amp; Menu | Панель и меню |
| 19 | The Cinnamon panel and its menus: their own colors, label weight, height, roundness, gradient and see-through. Left alone, they follow Global. | Панель Cinnamon и её меню: свои цвета, начертание подписей, высота, скругление, градиент и прозрачность. Если их не трогать, они следуют вкладке Общее. |
| 20 | Title bars and window buttons: colors, height, gradient, border, roundness, and a choice of button styles and Minimize, Maximize and Close glyphs. When these change, Apply restarts Cinnamon by itself (your windows stay open), as window borders only reload then. On Wayland, Cinnamon can't restart: most title bars change right away, the rest at your next login. | Заголовки и кнопки окон: цвета, высота, градиент, рамка, скругление, а также выбор стилей кнопок и значков для «Свернуть», «Развернуть» и «Закрыть». Когда они меняются, «Применить» сам перезапускает Cinnamon (окна остаются открытыми), так как рамки окон перезагружаются только тогда. В Wayland Cinnamon не может перезапуститься: большинство заголовков окон меняется сразу, остальные — при следующем входе в систему. |
| 21 | The terminal follows the theme, or pick one of the color sets, or your own colors. | Терминал следует теме, или выберите один из наборов цветов, или свои цвета. |
| 22 | Tooltips, scrollbars (overlay or classic, roundness, width), sliders, switches and the focus ring. | Подсказки, полосы прокрутки (поверх содержимого или классические, скругление, ширина), ползунки, переключатели и рамка фокуса. |
| 23 | Folder icons in your colors, in six styles. Only the folders change; other icons stay as they were. The folder color follows your accent unless you pick one; on xl-Big Baddy, the second color is its racing stripes. Off until you switch it on. | Значки папок в ваших цветах, в шести стилях. Меняются только папки; остальные значки остаются как были. Цвет папки следует за акцентом, если вы не выберете свой; у xl-Big Baddy второй цвет — это его гоночные полосы. Выключено, пока вы не включите. |
| 24 | Linux apps come in a few kinds, and each looks for its colors in its own place. These switches bring your colors to the hodgepodge that doesn't read the theme on its own: GNOME-style apps, Flatpak apps, Qt apps like VLC, and text editors. <b>Scan my apps</b> shows which of your apps are which kind; <b>Take colors out of apps</b> removes them until the next Apply. Pick another theme in Mint's settings and Theme Roller's colors leave your apps by themselves. | Приложения Linux бывают нескольких видов, и каждый ищет свои цвета в своём месте. Эти переключатели доносят ваши цвета до той пёстрой смеси, что не читает тему сама: приложений в стиле GNOME, приложений Flatpak, приложений Qt вроде VLC и текстовых редакторов. <b>Проверить мои приложения</b> показывает, какого вида каждое из ваших приложений; <b>Убрать цвета из приложений</b> убирает их до следующего «Применить». Выберите другую тему в настройках Mint, и цвета Theme Roller сами уйдут из ваших приложений. |
| 25 ✂ | Import &amp; Export | Импорт и экспорт |
| 26 | Share a theme as one <tt>.xltheme</tt> file, and add themes others shared with you. | Делитесь темой как одним файлом <tt>.xltheme</tt> и добавляйте темы, которыми поделились с вами. |
| 27 ✂ | Accent | Акцент |
| 28 ✂ | Background | Фон |
| 29 ✂ | Size | Размер |
| 30 ✂ | Text | Текст |
| 31 ✂ | Gradient | Градиент |
| 32 ✂ | Hover in (ms) | Появление (мс) |
| 33 ✂ | Roundness | Скругление |
| 34 ✂ | Depth | Глубина |
| 35 ✂ | Hover out (ms) | Угасание (мс) |
| 36 ✂ | Hover strength | Сила наведения |
| 37 ✂ | Unfocused depth | Глубина без фокуса |
| 38 ✂ | Label weight | Начертание |
| 39 ✂ | Opacity | Непрозрачность |
| 40 ✂ | Height | Высота |
| 41 ✂ | Notification opacity | Непрозр. уведомл. |
| 42 ✂ | Menu-item roundness | Скругл. пунктов |
| 43 ✂ | Border | Рамка |
| 44 ✂ | Title bar | Заголовок |
| 45 ✂ | Title text | Текст заголовка |
| 46 ✂ | Border width | Толщина рамки |
| 47 ✂ | Round bottom corners | Скруглить нижние углы |
| 48 ✂ | Title bar height | Высота заголовка |
| 49 ✂ | Window roundness | Скругл. окон |
| 50 ✂ | Buttons on the | Кнопки |
| 51 ✂ | Title bar gradient | Градиент заголовка |
| 52 ✂ | Button roundness | Скругл. кнопок |
| 53 ✂ | Button spacing | Отступ кнопок |
| 54 ✂ | Button style | Стиль кнопок |
| 55 ✂ | Glyphs | Значки |
| 56 ✂ | Color | Цвет |
| 57 ✂ | Mode | Режим |
| 58 ✂ | Style | Стиль |
| 59 ✂ | Width | Ширина |
| 60 ✂ | GNOME-style apps | GNOME-приложения |
| 61 ✂ | Custom folder style | Свой стиль папок |
| 62 ✂ | Folder color | Цвет папки |
| 63 ✂ | Second color | Второй цвет |
| 64 ✂ | Velocitty opacity | Непрозрачность Velocitty |
| 65 ✂ | Flatpak apps | Flatpak |
| 66 ✂ | Qt apps (VLC…) | Qt (VLC…) |
| 67 ✂ | Text editors (Xed…) | Редакторы (Xed…) |
| 68 ✂ | Menu style | Стиль меню |
| 69 ✂ | Panel style | Стиль панели |
| 70 ✂ | Tooltips | Подсказки |
| 71 ✂ | Scrollbars | Полосы прокрутки |
| 72 ✂ | Sliders | Ползунки |
| 73 ✂ | Switches | Переключатели |
| 74 ✂ | Focus ring | Рамка фокуса |
| 75 | Colors left on “Follow theme” use the Global colors. | Цвета на «Следовать теме» берутся с вкладки Общее. |
| 76 | Colors left on “Follow theme” come from the Global colors. | Цвета на «Следовать теме» берутся с вкладки Общее. |
| 77 | Left on “Follow theme”, the terminal uses the theme's content colors. | На «Следовать теме» терминал использует цвета содержимого темы. |
| 78 | Linux apps come in a few kinds, and each looks for its colors in its own place. Theme Roller brings your theme to all of them. These are already set, so you only need this tab if an app doesn't match. | Приложения Linux бывают нескольких видов, и каждый ищет свои цвета в своём месте. Theme Roller доносит вашу тему до всех. Всё уже настроено, так что эта вкладка нужна, только если какое-то приложение не совпадает. |
| 79 | GNOME apps such as Calculator and Text Editor (libadwaita). Colors: your colors, and GNOME's accent to match. Full: also your buttons, title buttons and tabs; this overrides apps' own styling, so some lose colors of their own (Flatpak ones need Flatpak apps on). Reopen apps to see changes. | Приложения GNOME, например Калькулятор и Текстовый редактор (libadwaita). Цвета: ваши цвета и подходящий акцент GNOME. Полностью: ещё и ваши кнопки, кнопки заголовка и вкладки; это заменяет собственное оформление приложений, поэтому некоторые теряют свои цвета (приложениям Flatpak нужен включённый Flatpak). Откройте приложения заново, чтобы увидеть изменения. |
| 80 | Lets Flatpak apps read your theme, so they get its colors. Reopen open apps to see them. | Позволяет приложениям Flatpak читать вашу тему, чтобы они получали её цвета. Откройте открытые приложения заново, чтобы увидеть их. |
| 81 | Flatpak isn't installed. | Flatpak не установлен. |
| 82 ✂ | A–Z | А–Я |
| 83 ✂ | Newest | Новые |
| 84 ✂ | Oldest | Старые |
| 85 ✂ | Z–A | Я–А |
| 86 ✂ | Colors | Цвета |
| 87 ✂ | Full | Полностью |
| 88 ✂ | Off | Нет |
| 89 | Preview: nothing changes on the desktop until Apply | Предпросмотр: на рабочем столе ничего не меняется до «Применить» |
| 90 ✂ | Apply | Применить |
| 91 ✂ | Revert | Вернуть |
| 92 | Put the previous theme back on the desktop (your settings here stay) | Вернуть на рабочий стол предыдущую тему (ваши настройки здесь остаются) |
| 93 | Back where you left off: your changes in Custom, not applied yet. Apply puts them on the desktop. | Там, где вы остановились: ваши изменения в «Своя», ещё не применены. «Применить» перенесёт их на рабочий стол. |
| 94 | Cinnamon's Themes settings set the scrollbar width ({px}px), which overrides this. Turn off “{switch}” there to use this slider. | Настройки тем Cinnamon задают ширину полос прокрутки ({px}px), и она перекрывает эту. Отключите там «{switch}», чтобы пользоваться этим ползунком. |
| 95 ✂ | Scan my apps | Проверить мои приложения |
| 96 | Lists the apps on this computer by kind, and whether Theme Roller reaches them: the answer to “why doesn't this app match?” | Показывает приложения на этом компьютере по видам и доходит ли до них Theme Roller: ответ на вопрос «почему это приложение не совпадает?» |
| 97 ✂ | Reset {tab} | Сбросить: {tab} |
| 98 ✂ | Reset All to Theme Defaults | Сбросить всё |
| 99 ✂ | No stripes | Без полос |
| 100 ✂ | Save Theme… | Сохранить… |
| 101 | Keep your Custom settings as a theme with its own name | Сохранить настройки «Своей» как тему с собственным именем |
| 102 ✂ | Duplicate | Копия |
| 103 | Save a copy of the selected theme as one of your themes | Сохранить копию выбранной темы как одну из своих |
| 104 ✂ | Rename | Переименовать |
| 105 | Rename one of your themes (built-in themes keep their names) | Переименовать одну из своих тем (встроенные темы сохраняют имена) |
| 106 ✂ | Delete | Удалить |
| 107 ✂ | Sort: | Сортировка: |
| 108 ✂ | Your theme | Ваша тема |
| 109 ✂ | Your latest changes | Ваши последние изменения |
| 110 | Your latest changes, based on {theme} | Ваши последние изменения, на основе {theme} |
| 111 ✂ | Your style | Ваш стиль |
| 112 ✂ | Theme default | По умолчанию для темы |
| 113 | Off: switch it on in the Integration tab | Выключено: включите на вкладке Интеграция |
| 114 ✂ | On | Включено |
| 115 | Follow the theme on their own | Сами следуют теме |
| 116 | Nothing to do: they always match. | Ничего делать не нужно: они всегда совпадают. |
| 117 ✂ | Colors on | Цвета включены |
| 118 | Off: set GNOME-style apps to Colors in the Integration tab | Выключено: поставьте «GNOME-приложения» на «Цвета» на вкладке Интеграция |
| 119 ✂ | Colors and full styling on | Цвета и полное оформление включены |
| 120 | . GNOME-style ones also need GNOME-style apps set to Colors | . Приложениям в стиле GNOME нужен ещё «GNOME-приложения» на «Цвета» |
| 121 ✂ | Qt apps | Приложения Qt |
| 122 ✂ | Text editors | Текстовые редакторы |
| 123 ✂ | Run in a terminal | Запускаются в терминале |
| 124 | They use the terminal's colors (Terminal tab). | Используют цвета терминала (вкладка Терминал). |
| 125 | They draw their own look; no theme reaches them. | Рисуют свой собственный вид; никакая тема до них не доходит. |
| 126 ✂ | Web-based apps | Веб-приложения |
| 127 ✂ | Couldn't tell | Не удалось определить |
| 128 | Many of these draw their own look. | Многие из них рисуют свой собственный вид. |
| 129 ✂ | Your apps | Ваши приложения |
| 130 ✂ | Close | Закрыть |
| 131 | {count} apps in your menu, by kind. Changes show after Apply, in apps opened afterwards. | Приложений в вашем меню: {count}, по видам. Изменения видны после «Применить», в приложениях, открытых после этого. |
| 132 ✂ | Take colors out of apps | Убрать цвета из приложений |
| 133 | Theme Roller's colors are out of your apps. Reopen open apps. The next Apply puts them back. | Цвета Theme Roller убраны из ваших приложений. Откройте открытые приложения заново. Следующее «Применить» вернёт их. |
| 134 | Removes Theme Roller's colors from all apps now. Your settings and the theme stay; the next Apply puts the colors back. | Сразу убирает цвета Theme Roller из всех приложений. Ваши настройки и тема остаются; следующее «Применить» вернёт цвета. |
| 135 ✂ | Colors from | Цвета из |
| 136 ✂ | Wallpaper | Обои |
| 137 | Take an accent from your desktop wallpaper | Взять акцентный цвет с обоев рабочего стола |
| 138 ✂ | Image… | Картинка… |
| 139 | Take an accent from any picture | Взять акцентный цвет из любой картинки |
| 140 ✂ | Take colors from a picture | Взять цвета из картинки |
| 141 ✂ | Cancel | Отмена |
| 142 ✂ | Use | Выбрать |
| 143 ✂ | Pictures | Изображения |
| 144 | Couldn't find your wallpaper (Cinnamon's background setting has no picture). | Не удалось найти обои (у фона Cinnamon нет картинки). |
| 145 | Couldn't read {file}: {problem} | Не удалось прочитать {file}: {problem} |
| 146 ✂ | Use {color} as the accent | Сделать {color} акцентным цветом |
| 147 | Accent from {file}. Or click another color. | Акцент взят из {file}. Или нажмите другой цвет. |
| 148 | {file} has no colors vivid enough for an accent. | В {file} нет цветов, достаточно ярких для акцента. |
| 149 | The xl-Cheeselooks theme maker for Linux Mint and the Cinnamon desktop: your colors and shapes, drawn by a style, for GTK 3 and GTK 4 apps, libadwaita apps, the Cinnamon panel and menus, and the window borders. | Создатель темы xl-Cheeselooks для Linux Mint и рабочего стола Cinnamon: ваши цвета и формы, нарисованные стилем, для приложений GTK 3 и GTK 4, приложений libadwaita, панели и меню Cinnamon и рамок окон. |
| 150 ✂ | Website | Сайт |
| 151 | Enjoying {app}? It's free and always will be. | Нравится {app}? Он бесплатный и таким останется. |
| 152 ✂ | Leave a tip ☕ | Оставить чаевые ☕ |
| 153 | Developed with the help of Claude, an AI assistant by Anthropic | Разработано с помощью Claude, ИИ-ассистента от Anthropic |
| 154 | This program comes with absolutely no warranty.<br>See the <a href='https://www.gnu.org/licenses/gpl-3.0.html'>GNU General Public License, version 3 or later</a> for details. | Эта программа предоставляется без каких-либо гарантий.<br>Подробнее см. <a href='https://www.gnu.org/licenses/gpl-3.0.html'>Стандартную общественную лицензию GNU версии 3 или более поздней</a>. |
| 155 ✂ | Remove from my desktop… | Убрать с рабочего стола… |
| 156 | Before uninstalling Theme Roller: puts Mint's default theme back and takes Theme Roller's colors out of your apps | Перед удалением Theme Roller: возвращает стандартную тему Mint и убирает цвета Theme Roller из ваших приложений |
| 157 | Remove Theme Roller from your desktop? | Убрать Theme Roller с рабочего стола? |
| 158 | Mint's default theme comes back, Theme Roller's colors leave your apps, and the theme watcher stops starting at login. Your settings and your own themes stay, so you can pick up where you left off. Do this before uninstalling Theme Roller. | Вернётся стандартная тема Mint, цвета Theme Roller уйдут из ваших приложений, а наблюдатель за темой перестанет запускаться при входе. Ваши настройки и собственные темы останутся, так что вы сможете продолжить с того же места. Сделайте это перед удалением Theme Roller. |
| 159 | Removing… the desktop flickers once while it reloads. | Удаление… рабочий стол один раз мигнёт при перезагрузке. |
| 160 | Theme Roller is off your desktop. You can uninstall it now; Apply puts it back. | Theme Roller убран с рабочего стола. Теперь его можно удалить; «Применить» вернёт его. |
| 161 ✂ | Remove failed: {problem} | Не удалось убрать: {problem} |
| 162 ✂ | Create a starter style… | Создать начальный стиль… |
| 163 | Check a style sheet for issues… | Проверить файл стиля… |
| 164 | Pick a style.toml: it's checked as Theme Roller reads it, and any problems are listed with what to fix | Выберите style.toml: он проверяется так, как его читает Theme Roller, и все проблемы перечисляются с тем, что нужно исправить |
| 165 ✂ | Full documentation (online) | Полная документация (в сети) |
| 166 ✂ | Check a style sheet | Проверить файл стиля |
| 167 ✂ | Check | Проверить |
| 168 ✂ | Style sheets (style.toml) | Файлы стилей (style.toml) |
| 169 ✂ | “{style}” looks good | «{style}» в порядке |
| 170 ✂ | Warning: {problem} | Предупреждение: {problem} |
| 171 | No problems found. Pick it on the Style tab to use it. | Проблем не найдено. Выберите его на вкладке Стиль, чтобы использовать. |
| 172 ✂ | Problems to fix: {count} | Нужно исправить проблем: {count} |
| 173 | Fix these in the file, then check it again. | Исправьте их в файле и проверьте снова. |
| 174 ✂ | the style needs a name | стилю нужно имя |
| 175 | names can be up to {count} characters | имя может быть длиной до {count} символов |
| 176 | names can't contain / or start with a dot | имя не может содержать / или начинаться с точки |
| 177 | there's already a style called {name} | стиль с именем {name} уже есть |
| 178 ✂ | Create Style | Создать стиль |
| 179 | Give your new style a good name. | Дайте новому стилю хорошее имя. |
| 180 ✂ | My Style | Мой стиль |
| 181 ✂ | Create | Создать |
| 182 | Created {file}. Edit it, then pick it on the Style tab. | Создан {file}. Отредактируйте его, затем выберите на вкладке Стиль. |
| 183 | Share a theme as one file (.xltheme). It holds every setting, the theme's name, the version of Theme Roller it was made with, and your style when the theme uses one of your own, so the person importing it gets exactly your look. | Делитесь темой как одним файлом (.xltheme). В нём каждая настройка, имя темы, версия Theme Roller, в которой она сделана, и ваш стиль, если тема использует ваш собственный, так что импортировавший получит в точности ваш вид. |
| 184 | Only themes made with Theme Roller (.xltheme files) can be imported. Themes installed on your computer, in ~/.themes or /usr/share/themes, can't: they're finished style sheets, with no settings for Theme Roller to read. | Импортировать можно только темы, созданные в Theme Roller (файлы .xltheme). Темы, установленные на компьютере, в ~/.themes или /usr/share/themes, — нельзя: это готовые таблицы стилей без настроек, которые Theme Roller мог бы прочитать. |
| 185 ✂ | Export the current theme… | Экспортировать текущую тему… |
| 186 ✂ | Import a theme… | Импортировать тему… |
| 187 ✂ | Preview | Предпросмотр |
| 188 ✂ | Edit | Правка |
| 189 ✂ | File | Файл |
| 190 ✂ | View | Вид |
| 191 ✂ | Open | Открыть |
| 192 ✂ | Quit | Выход |
| 193 ✂ | Button | Кнопка |
| 194 ✂ | Suggested | Основная |
| 195 ✂ | Toggled | Нажатая |
| 196 ✂ | A tooltip on {button} | Подсказка к кнопке «{button}» |
| 197 ✂ | Center | Центр |
| 198 ✂ | Left | Слева |
| 199 ✂ | Right | Справа |
| 200 ✂ | Some text | Немного текста |
| 201 ✂ | Tooltip | Подсказка |
| 202 ✂ | Radio | Выбор |
| 203 ✂ | Advanced | Дополнительно |
| 204 ✂ | General | Основное |
| 205 ✂ | Fifth row | Пятая строка |
| 206 ✂ | First row | Первая строка |
| 207 ✂ | Fourth row | Четвёртая строка |
| 208 ✂ | Selected row | Выбранная строка |
| 209 ✂ | Third row | Третья строка |
| 210 ✂ | Eighth row | Восьмая строка |
| 211 ✂ | Seventh row | Седьмая строка |
| 212 ✂ | Sixth row | Шестая строка |
| 213 ✂ | Desktop  Documents  Music | Рабочий стол  Документы  Музыка |
| 214 ✂ | Accessories | Стандартные |
| 215 ✂ | Favorites | Избранное |
| 216 ✂ | Graphics | Графика |
| 217 ✂ | Calculator | Калькулятор |
| 218 ✂ | Files | Файлы |
| 219 | Panel and menu (drawn preview) | Панель и меню (нарисованный предпросмотр) |
| 220 ✂ | Menu | Меню |
| 221 ✂ | Browser | Браузер |
| 222 ✂ | Can't preview: {problem} | Предпросмотр невозможен: {problem} |
| 223 | Preview CSS problem: {problem} | Проблема CSS в предпросмотре: {problem} |
| 224 ✂ | None | Нет |
| 225 ✂ | Follow theme | Следовать теме |
| 226 ✂ | Custom | Своя |
| 227 ✂ | <b>{name}</b> folder style | Стиль папок <b>{name}</b> |
| 228 | Put every tab back to {theme}. Your latest changes stay in Custom. | Вернуть все вкладки к {theme}. Ваши последние изменения остаются в «Своей». |
| 229 | Put Global back to {theme}. Other tabs keep what you set there, but colors on “Follow theme” and shapes that follow Global change with it. | Вернуть вкладку Общее к {theme}. Другие вкладки сохраняют ваши настройки, но цвета на «Следовать теме» и формы, следующие вкладке Общее, изменятся вместе с ней. |
| 230 | Put {tab} back to {theme} (other tabs stay as they are) | Вернуть «{tab}» к {theme} (другие вкладки остаются как есть) |
| 231 ✂ | Theme: {theme} | Тема: {theme} |
| 232 | Every tab reset to {theme}. Your latest changes are still in Custom. | Все вкладки сброшены к {theme}. Ваши последние изменения по-прежнему в «Своей». |
| 233 | {tab} reset to {theme}. | «{tab}» сброшено к {theme}. |
| 234 ✂ | Save Theme | Сохранить тему |
| 235 ✂ | Save | Сохранить |
| 236 | Name your theme. It uses the style “{style}” and all your current settings. | Назовите свою тему. Она использует стиль «{style}» и все ваши текущие настройки. |
| 237 ✂ | {theme} copy | {theme} (копия) |
| 238 | Up to {count} characters. Built-in themes can't be replaced; your own can. | До {count} символов. Встроенные темы заменить нельзя, свои — можно. |
| 239 | Replace your theme “{theme}”? | Заменить вашу тему «{theme}»? |
| 240 | Saved the theme “{theme}”. | Тема «{theme}» сохранена. |
| 241 ✂ | OK | ОК |
| 242 ✂ | Duplicate Theme | Дублировать тему |
| 243 | A copy of “{theme}”, as one of your themes: | Копия «{theme}» как одна из ваших тем: |
| 244 | Duplicated “{theme}” as “{copy}”. | «{theme}» продублирована как «{copy}». |
| 245 ✂ | A new name for “{theme}”: | Новое имя для «{theme}»: |
| 246 ✂ | Rename Theme | Переименовать тему |
| 247 | Renamed “{old}” to “{new}”. | «{old}» переименована в «{new}». |
| 248 | Delete your theme “{theme}”? Its style stays installed. | Удалить вашу тему «{theme}»? Её стиль останется установленным. |
| 249 ✂ | My theme | Моя тема |
| 250 ✂ | Export theme | Экспорт темы |
| 251 ✂ | Exported “{theme}” to {file} | «{theme}» экспортирована в {file} |
| 252 ✂ | Export failed: {problem} | Не удалось экспортировать: {problem} |
| 253 ✂ | Import theme | Импорт темы |
| 254 ✂ | Theme Roller themes | Темы Theme Roller |
| 255 | Imported “{theme}”. | «{theme}» импортирована. |
| 256 ✂ | Import failed: {problem} | Не удалось импортировать: {problem} |
| 257 | Applying… the desktop flickers once while it reloads. | Применение… рабочий стол один раз мигнёт при перезагрузке. |
| 258 ✂ | Apply failed: {problem} | Не удалось применить: {problem} |
| 259 | “{theme}” is on the desktop. Revert puts the previous theme back. | «{theme}» на рабочем столе. «Вернуть» вернёт предыдущую тему. |
| 260 | Reopen Velocitty to see the changes. | Перезапустите Velocitty, чтобы увидеть изменения. |
| 261 | Some older apps' title bars change at your next login. | У некоторых старых приложений заголовки окон изменятся при следующем входе в систему. |
| 262 | These title bars change at your next login: {apps} | Эти заголовки окон изменятся при следующем входе в систему: {apps} |
| 263 ✂ | Qt apps now match your theme | Приложения Qt теперь совпадают с вашей темой |
| 264 | Reverting… the desktop flickers once while it reloads. | Возврат… рабочий стол один раз мигнёт при перезагрузке. |
| 265 ✂ | Revert failed: {problem} | Не удалось вернуть: {problem} |
| 266 | The previous theme is back on the desktop. Your settings here are unchanged. | Предыдущая тема снова на рабочем столе. Ваши настройки здесь не изменились. |
| 267 ✂ | GNOME runtime | среда GNOME |
| 268 ✂ | KDE runtime | среда KDE |
| 269 | Gives Xed, gedit and Meld a color scheme from your theme, mainly for syntax colors and highlights. Most editors' own schemes follow your theme too. Reopen them to see changes. | Даёт Xed, gedit и Meld цветовую схему из вашей темы, в основном для подсветки синтаксиса и выделений. Собственные схемы большинства редакторов тоже следуют вашей теме. Откройте их заново, чтобы увидеть изменения. |
| 270 ✂ | Racing stripes | Гоночные полосы |
| 271 | Binders in your colors: the folder color follows your accent. Racing stripes are off until you pick a color for them; No stripes takes them off again. Every other icon stays as in your current icon theme. Apply to use them. | Папки-скоросшиватели в ваших цветах: цвет папки следует за акцентом. Гоночные полосы выключены, пока вы не выберете для них цвет; «Без полос» снова убирает их. Все остальные значки остаются как в вашей текущей теме значков. Нажмите «Применить», чтобы использовать их. |
| 272 ✂ | Wavy lines | Волнистые линии |
| 273 | Binders in your colors: the folder color follows your accent, and the wavy lines a darker shade of it. Choose either and both keep their colors from then on; Reset Icons follows the theme again. Every other icon stays as in your current icon theme. Apply to use them. | Папки-скоросшиватели в ваших цветах: цвет папки следует за акцентом, а волнистые линии — за его более тёмным оттенком. Выберите любой из них, и оба сохранят свои цвета; «Сбросить: Значки» снова следует теме. Все остальные значки остаются как в вашей текущей теме значков. Нажмите «Применить», чтобы использовать их. |
| 274 | Your Qt apps now use your theme's colors.<br><br>Your previous Qt setup is saved: {saved}.<br><br>Turning off Integration → Qt apps puts it back. | Ваши приложения Qt теперь используют цвета вашей темы.<br><br>Ваша прежняя настройка Qt сохранена: {saved}.<br><br>Выключите «Интеграция → Qt», чтобы вернуть её. |
| 275 | The first time, log out and back in to see your colors in Qt apps; after that, reopening them is enough. If you had your own Qt setup, it's saved and comes back when this is off. | В первый раз выйдите из сеанса и войдите снова, чтобы увидеть свои цвета в приложениях Qt; потом достаточно открыть их заново. Если у вас была своя настройка Qt, она сохраняется и возвращается, когда это выключено. |
| 276 | Needs qt5ct: sudo apt install qt5ct | Нужен qt5ct: sudo apt install qt5ct |
| 277 | give the theme a name (not “Custom”) | дайте теме имя (не «Своя») |
| 278 | a theme's name can be up to {count} characters ({given} given) | имя темы может быть длиной до {count} символов (сейчас {given}) |
| 279 | “{theme}” is a built-in theme: choose another name | «{theme}» — встроенная тема: выберите другое имя |
| 280 | you already have a theme called “{theme}” | у вас уже есть тема «{theme}» |
| 281 | there's already a theme called “{theme}” | тема «{theme}» уже есть |
| 282 | couldn't find a free name for the copy | не удалось подобрать свободное имя для копии |
| 283 | built-in themes can't be renamed: duplicate it instead | встроенные темы нельзя переименовать: продублируйте её |
| 284 | built-in themes can't be deleted | встроенные темы нельзя удалить |
| 285 | {file} isn't a Theme Roller theme file | {file} — не файл темы Theme Roller |
| 286 | This theme was made with a newer Theme Roller ({version}). Some of it may not show as intended; updating Theme Roller is recommended. | Эта тема сделана в более новом Theme Roller ({version}). Часть её может выглядеть не так, как задумано; рекомендуется обновить Theme Roller. |
| 287 | You already have a style folder “{folder}”: kept yours, so the theme uses your copy of that style. | У вас уже есть папка стиля «{folder}»: оставлена ваша, так что тема использует вашу копию этого стиля. |
| 288 | the theme file contains an unsafe path | файл темы содержит небезопасный путь |
| 289 | The theme's name was longer than {count} characters: shortened to “{theme}”. | Имя темы было длиннее {count} символов: сокращено до «{theme}». |
| 290 | A theme called “{theme}” already exists: imported as “{copy}”. | Тема «{theme}» уже есть: импортирована как «{copy}». |
| 291 ✂ | Chevrons | Уголки |
| 292 ✂ | Regular | Обычный |
| 293 ✂ | Thin | Тонкие |
| 294 ✂ | Icon Theme | Тема значков |
| 295 ✂ | Marks | Знаки |
| 296 ✂ | This way, please | Сюда, пожалуйста |
| 297 ✂ | Bold | Жирный |
| 298 ✂ | Classic | Классические |
| 299 ✂ | Dashed | Штрихи |
| 300 ✂ | Dotted | Точки |
| 301 ✂ | Follow global | Следовать Общему |
| 302 ✂ | Light | Светлый |
| 303 ✂ | Overlay | Поверх |
| 304 ✂ | Separate colors | Свои цвета |
| 305 ✂ | Solid | Сплошная |
