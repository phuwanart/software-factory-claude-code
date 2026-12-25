# UI

Read it when you change anything visual: a page, a partial, a Stimulus controller, styles or UI text. Feature screens are specified in `design/`.

- **Hotwire first**: Turbo Drive → Frames → Streams → Stimulus, lightest first. Stimulus controllers come from `bin/rails g stimulus`.
- **Styles**: <fill: where styles live, e.g. Tailwind utility classes in the views, written out in full (never interpolated: Tailwind only builds literal class names)>
- **Palette**: <fill: the colours in use for text, borders, backgrounds, primary actions, focus and errors>
- **Buttons**: <fill: the class lists of the primary and secondary buttons, and the file to copy one from>
- **Layout**: <fill: the page container and how rows are laid out>
- **Forms**: <fill: how fields and error messages are laid out; error messages sit in a `role="alert"` block>
- **Act in place**: an action inside a section redraws only that section (Turbo Frame or Stream), keeping scroll position and focus; reload the page only when the change reaches beyond it.
- **Links and buttons**: a link goes somewhere, a button does something; an action that changes data uses `button_to` or a form, never `link_to` with `data-turbo-method`.
- **Accessibility**: every field has a label (`sr-only` if hidden); text keeps 4.5:1 contrast.
- **Check by eye** at 375px and 1280px, with long and short content, before calling a visual change done.
