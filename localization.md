# Language-aware map generation / 地图语言适配

Use this workflow when the player asks for a map in another language. This is an agent-assisted translation workflow, not a built-in language switch or a promise that every language has already been translated. The bundled template currently starts in Simplified Chinese.

## Separate three choices

- `ui_language`: BCP 47 language tag for the generated HTML interface, such as `en`, `ja`, `de`, `fr`, `es`, `ko` or `ar`.
- `place_name_policy`: `preserve`, `transliterate`, `translate`, or `bilingual`. Preserve intentional names unless the player requests otherwise. UI translation alone must not change city data.
- `documentation_language`: Language of the instructions delivered with the map. A bilingual post does not imply a bilingual map.

If the player specifies a language, use it. Otherwise use the language of their request for UI text and preserve place names. If these conflict with an explicit city profile, clarify only the conflict. Do not infer the city's naming culture from the UI language.

## Editing the HTML

1. Render/extract normally, then use `map_bundle.py unpack` on a working copy of the resulting HTML. `render_city_html.py` still expects the base Chinese template; do not pass it a translated template whose heading no longer matches its city-heading rule. Localize after rendering.
2. Translate visible text in `template.html`, including title, headings, buttons, options, placeholders, tooltips, legends, source notes, empty states, `aria-label` values and export captions. Set `<html lang="…">` to the requested language. Use `dir="rtl"` and layout review when appropriate, but preserve geographic directions and map coordinates.
3. Inspect `app.js`, `transit-core.js` and `drive-core.js` for user-facing dynamic messages: results, errors, transfer instructions, units, route summaries, compass captions, turn advice, playback controls, image export and toast messages. Translate these as well. Do not translate internal IDs, object keys, enums, selectors, event names or comparison tokens. Some category strings also serve as internal keys; keep their identity stable and add a display-label mapping instead of changing only one occurrence.
4. Avoid whole-file substitutions that could alter route decisions, selectors or city names. Preserve interpolation placeholders, escaping and the five-script layout. Use UTF-8, suitable font fallbacks, plural rules and `Intl.NumberFormat` where useful. Display conversions must not change stored metric geometry or routing costs. The Chinese population unit 万 means 10,000 people: convert the number and label together.
5. Keep `map-data.json` identical for UI-only changes. If place names are explicitly changed, use exact entity IDs and a reviewed naming plan, and compare all non-naming fields. Sync search, labels, station sequences and route guidance. Use local naming grammar rather than forcing Chinese ordinals into every language.
6. Repack to a new final HTML with `map_bundle.py pack`. Verify every inline script with a JavaScript syntax check. Open it in a browser and exercise search, a road detail, category/line selection, route results/errors, driving playback and export. Check mobile layout and long labels. Inspect residual source-language text individually: preserved Chinese place names are expected when requested; Chinese interface text is not.

No external translation service or runtime CDN is needed in the delivered HTML. Do not publish saves, screenshots or full map data merely because a language was requested.

## Copyable player prompts

Replace the city/reference and file path with your own. These prompts ask the agent to perform and verify the translation; they do not activate an existing runtime language toggle.

### English — English interface, preserved city names

> Use $cities-skylines-save-map on my latest city save or final HTML. Generate a standalone offline HTML map with all interface text in English (ui_language=en), including search, public transport, route errors, navigation, driving playback, export captions and accessibility labels. Preserve existing place names in their original script. Apply my city's naming culture only to unnamed entities. Both carriageways of each highway must share one name and route number. Keep geometry, directions, speeds and transit connectivity unchanged. Localize after rendering, verify desktop and mobile behavior, and do not write back to the save unless I ask.

### 简体中文 — 英文界面，中文地名

> 使用 $cities-skylines-save-map 处理我的最新存档或最终 HTML。导出的地图界面用英文（ui_language=en），包括搜索、公交筛选、路线报错、导航、驾驶、导出图片及无障碍标签；城市、街道、车站等专名保留中文。新增地名仍按我指定的城市文化命名。不要把英文界面理解为英美式地名。渲染后再做界面翻译，保持路网和导航成本不变，检查手机和桌面效果，不回写原存档。

### 日本語

> $cities-skylines-save-map を使い、最新のセーブデータまたは完成済み HTML からオフライン地図を作ってください。UI は日本語（ui_language=ja）、既存の地名は原表記を維持してください。検索、公共交通、経路案内、エラー、走行再生、画像出力、アクセシビリティの文言も日本語にしてください。新しい名称は私の都市設定に従い、高速道路の上下線は同じ名称・路線番号に統一してください。道路形状や通行方向、速度、交通接続は変えず、PC とスマートフォンで確認してください。

### Deutsch

> Verwende $cities-skylines-save-map für meinen neuesten Spielstand oder meine fertige HTML-Karte. Erzeuge eine offline nutzbare HTML-Karte mit vollständig deutscher Oberfläche (ui_language=de), einschließlich Suche, ÖPNV, Routenmeldungen, Fahrtwiedergabe, Bildexport und barrierefreier Beschriftungen. Behalte vorhandene Ortsnamen in ihrer Originalschreibweise. Benenne neue Orte nach meiner Stadtwelt. Beide Richtungsfahrbahnen einer Autobahn sollen denselben Namen und dieselbe Nummer tragen. Geometrie, Fahrtrichtungen, Geschwindigkeiten und Verkehrsverbindungen müssen unverändert bleiben. Prüfe Desktop- und Mobilansicht.

### Français

> Utilise $cities-skylines-save-map pour mon dernier fichier de sauvegarde ou ma carte HTML finale. Produis une carte HTML autonome avec une interface entièrement en français (ui_language=fr), y compris la recherche, les transports, les messages d’itinéraire, la simulation de conduite, l’export d’image et les libellés d’accessibilité. Conserve les noms propres existants dans leur écriture d’origine. Respecte le cadre culturel de ma ville pour les nouveaux noms. Les deux chaussées d’une autoroute doivent partager le même nom et le même numéro. Ne change ni la géométrie ni les directions, vitesses ou correspondances. Vérifie les versions mobile et bureau.

### Español

> Usa $cities-skylines-save-map con mi última partida o mi mapa HTML final. Genera un mapa HTML sin conexión con toda la interfaz en español (ui_language=es), incluidos búsqueda, transporte público, mensajes de rutas, reproducción de conducción, exportación de imágenes y etiquetas de accesibilidad. Conserva los topónimos existentes en su escritura original. Los nombres nuevos deben seguir la ambientación de mi ciudad. Ambas calzadas de cada autopista compartirán nombre y número. Mantén la geometría, los sentidos, las velocidades y las conexiones. Comprueba la vista móvil y de escritorio.

### 한국어

> $cities-skylines-save-map으로 최신 저장 파일이나 최종 HTML 지도를 처리해 주세요. 검색, 대중교통, 경로 안내와 오류, 주행 재생, 이미지 내보내기, 접근성 레이블을 포함한 모든 UI를 한국어(ui_language=ko)로 작성하고, 기존 지명은 원래 표기를 유지해 주세요. 새 이름은 제가 지정한 도시 설정을 따르고 고속도로의 양방향 차도는 같은 이름과 노선 번호를 사용해야 합니다. 도로 형상, 통행 방향, 속도와 교통 연결은 바꾸지 말고 PC와 모바일에서 확인해 주세요.

### Any language / 任意其他语言

> Use $cities-skylines-save-map. Set ui_language to [BCP 47 tag] and documentation_language to [language]. Set place_name_policy to [preserve/transliterate/translate/bilingual]. Use [my city culture and naming rules]. Translate all static and dynamic interface text after rendering, apply local number/plural conventions and RTL layout if needed, preserve map geometry and routing semantics, and verify the final offline HTML on desktop and mobile. Report any interface strings that remain untranslated.
