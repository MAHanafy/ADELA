"""The user guide in a window of ADELA's own, so help never depends on a web browser.

A browser can download a local page instead of showing it, block it, or lose the page served from this computer
once ADELA closes. This window reads the same Markdown pages that GitHub shows, renders them with the same
converter as the offline website, and draws them in a Tk text box: headings, lists, tables, pictures and links
between pages. It needs no browser, no network and no server. The browser is offered only as an extra.
"""

import html
import re
import tkinter as tk
import webbrowser
from html.parser import HTMLParser
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk

import automation
import guide
import theme

try:  # matplotlib brings Pillow; without it pictures are named instead of shown
    from PIL import Image, ImageTk
except ImportError:  # pragma: no cover
    Image = ImageTk = None

TIPS = {
    'Back': 'Go back to the page you read before (Alt+Left).',
    'Search the guide': 'List the guide pages that mention the words typed beside this button (Ctrl+F).',
    'Open in web browser': 'Show this page in your web browser instead. It works while ADELA is open.',
    'Close': 'Close the user guide (Esc).',
}
PAGE_OF_HTML = {guide.html_name(page): page for page in guide.PAGES}
PICTURE_WIDTH = 760  # widest picture, in 1/96 inch
# The colours of the web guide (guide.STYLE), so both look alike.
LINE_COLOUR, CODE_GROUND, NOTE_GROUND, MARK = '#d5dce3', '#eef1f4', '#eef5fb', '#fff1a8'


def page_title(page):
    return guide.NAV_TITLES.get(page) or guide.title_of(guide.source_path(page).read_text(encoding='utf-8'))


def resolve(href, page):
    """Where a link goes: ('page', page, section), ('web', url) or ('file', path)."""
    if href.startswith('#'):
        return ('page', page, href[1:] or None)
    if re.match(r'(https?|mailto):', href):
        return ('web', href)
    target, _, section = href.partition('#')
    name = Path(target).name
    if name in PAGE_OF_HTML:
        return ('page', PAGE_OF_HTML[name], section or None)
    if name in guide.PAGES:
        return ('page', name, section or None)
    return ('file', (guide.source_path(page).parent / target).resolve())


def plain_text(page):
    """The words of a page, for search."""
    body = guide.render(guide.source_path(page).read_text(encoding='utf-8'))
    words = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', body)).split())
    return re.sub(r' ([,.;:)!?])', r'\1', words)


def search(query, pages=guide.PAGES):
    """Pages whose text holds every word of the query, best first, each with a short snippet."""
    words = [w for w in query.lower().split() if w]
    found = []
    for page in pages:
        text = ' '.join(plain_text(page).split())
        lower = text.lower()
        if words and all(w in lower for w in words):
            at = lower.find(words[0])
            start, end = text.rfind(' ', 0, max(0, at - 40)) + 1, text.find(' ', at + 80)
            snippet = text[start : end if end > 0 else len(text)].strip()
            found.append((sum(lower.count(w) for w in words), page, snippet))
    found.sort(key=lambda item: -item[0])
    return [(page, snippet) for _, page, snippet in found]


class _Renderer(HTMLParser):
    """Draw the HTML of one guide page into a Text widget."""

    BLOCKS = {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'pre', 'blockquote', 'table', 'hr'}

    def __init__(self, viewer, page):
        super().__init__(convert_charrefs=True)
        self.viewer, self.page, self.text = viewer, page, viewer.text
        self.styles, self.lists, self.link = [], [], None
        self.table, self.row, self.cell = None, None, None
        self.heading_id = None

    # helpers
    def write(self, words, *extra):
        if not words:
            return
        tags = tuple(self.styles) + extra
        if self.lists:
            tags += (f'indent{min(len(self.lists), 3)}',)
        if self.link is not None:
            tags += ('link', self.link)
        self.text.insert('end', words, tags)

    def end_block(self, gap=True):
        content = self.text.get('1.0', 'end-1c')
        if not content:
            return
        if not content.endswith('\n'):
            self.text.insert('end', '\n')
        if gap and not self.text.get('1.0', 'end-1c').endswith('\n\n'):
            self.text.insert('end', '\n')

    # parser
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if self.cell is not None:
            if tag == 'br':
                self.cell.append(' ')
            return
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            self.end_block()
            if tag == 'h2':
                self.text.insert('end', '\n', ('rule',))  # the line above each section, as in the web guide
            name = tag if tag in ('h1', 'h2', 'h3') else 'h3'
            self.styles.append(name)
            if attrs.get('id'):
                self.text.mark_set('section-' + attrs['id'], 'end-1c')
                self.text.mark_gravity('section-' + attrs['id'], 'left')
        elif tag == 'p':
            if not self.lists:
                self.end_block()
        elif tag in ('ul', 'ol'):
            if not self.lists:
                self.end_block()
            elif not self.text.get('1.0', 'end-1c').endswith('\n'):
                self.text.insert('end', '\n')
            self.lists.append([tag, 0])
        elif tag == 'li':
            if not self.text.get('1.0', 'end-1c').endswith('\n'):
                self.text.insert('end', '\n')
            current = self.lists[-1] if self.lists else ['ul', 0]
            current[1] += 1
            self.write(f'{current[1]}. ' if current[0] == 'ol' else '\u2022 ')
        elif tag in ('strong', 'b', 'th'):
            self.styles.append('bold')
        elif tag == 'em':
            self.styles.append('italic')
        elif tag == 'code':
            self.styles.append('code')
        elif tag == 'kbd':
            self.styles.append('kbd')
        elif tag == 'pre':
            self.end_block()
            self.styles.append('code')
        elif tag == 'blockquote':
            self.end_block()
            self.styles.append('quote')
        elif tag == 'a' and attrs.get('href'):
            self.link = self.viewer.link_tag(attrs['href'], self.page)
        elif tag == 'img':
            self.viewer.picture(attrs.get('src', ''), attrs.get('alt', ''), self.page)
        elif tag == 'br':
            self.text.insert('end', '\n')
        elif tag == 'hr':
            self.end_block()
            self.text.insert('end', '\u2500' * 40 + '\n\n', ('muted',))
        elif tag == 'table':
            self.end_block()
            self.table = []
        elif tag == 'tr' and self.table is not None:
            self.row = []
            self.table.append(self.row)
        elif tag in ('td',) and self.row is not None:
            self.cell = []
        if tag == 'th' and self.row is not None:
            self.styles.pop()
            self.cell = []

    def handle_endtag(self, tag):
        if self.cell is not None:
            if tag in ('td', 'th'):
                self.row.append(' '.join(''.join(self.cell).split()))
                self.cell = None
            return
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            if self.styles:
                self.styles.pop()
            self.end_block()
        elif tag == 'p':
            self.end_block(gap=not self.lists)
        elif tag in ('ul', 'ol'):
            if self.lists:
                self.lists.pop()
            if not self.lists:
                self.end_block()
        elif tag in ('strong', 'b', 'em', 'code', 'kbd'):
            if self.styles:
                self.styles.pop()
        elif tag in ('pre', 'blockquote'):
            if self.styles:
                self.styles.pop()
            self.end_block()
        elif tag == 'a':
            self.link = None
        elif tag == 'table' and self.table is not None:
            self.draw_table(self.table)
            self.table = self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)
            return
        if self.table is not None:
            return
        if 'code' not in self.styles:
            data = re.sub(r'\s+', ' ', data)
            if self.text.get('end-2c', 'end-1c') in ('\n', '') or self.text.get('1.0', 'end-1c') == '':
                data = data.lstrip()
        self.write(data)

    def draw_table(self, rows):
        """A table as readable lines at any window width: the first cell in bold, the others below it."""
        if not rows:
            return
        header, body = rows[0], rows[1:]
        for row in body:
            if len(row) == 2:
                self.text.insert('end', row[0], ('bold',))
                self.text.insert('end', '\n' + row[1] + '\n', ('indent1',))
            else:
                self.text.insert('end', row[0] + '\n', ('bold',))
                for name, value in zip(header[1:], row[1:]):
                    if value:
                        self.text.insert('end', f'{name}: ', ('indent1', 'muted'))
                        self.text.insert('end', value + '\n', ('indent1',))
            self.text.insert('end', '\n')


def _rounded(canvas, x1, y1, x2, y2, radius, **options):
    """A rectangle with rounded corners, like the highlighted page in the web guide."""
    r = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    points = (
        x1 + r,
        y1,
        x2 - r,
        y1,
        x2,
        y1,
        x2,
        y1 + r,
        x2,
        y2 - r,
        x2,
        y2,
        x2 - r,
        y2,
        x1 + r,
        y2,
        x1,
        y2,
        x1,
        y2 - r,
        x1,
        y1 + r,
        x1,
        y1,
    )
    return canvas.create_polygon(points, smooth=True, **options)


class _Nav:
    """The guide's side menu, drawn like the web guide: pages, the current one highlighted, its sections below."""

    HOVER = '#e6edf3'

    def __init__(self, parent, on_page, on_section):
        self.on_page, self.on_section = on_page, on_section
        self.canvas = tk.Canvas(
            parent, background=theme.GROUND, highlightthickness=0, borderwidth=0, width=theme.px(260)
        )
        self.scroll = ttk.Scrollbar(parent, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.pack(side='left', fill='y')
        self.items, self.current, self.sections, self.active_section = [], None, [], None
        base = tkfont.nametofont('TkTextFont', root=parent)
        family, size = base.actual('family'), base.actual('size')
        self.font = tkfont.Font(root=parent, family=family, size=size + 1)
        self.bold = tkfont.Font(root=parent, family=family, size=size + 1, weight='bold')
        self.small = tkfont.Font(root=parent, family=family, size=size)
        self.canvas.bind('<Configure>', lambda event: self.draw())
        for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
            self.canvas.bind(sequence, self.wheel)

    def wheel(self, event):
        step = -1 if getattr(event, 'num', 0) == 4 or getattr(event, 'delta', 0) > 0 else 1
        self.canvas.yview_scroll(step, 'units')

    def set(self, pages, current, sections, active=None):
        self.items, self.current, self.sections, self.active_section = pages, current, sections, active
        self.draw()

    def _item(self, y, x, text, font, colour, tag, command, selected=False):
        canvas = self.canvas
        width = max(canvas.winfo_width(), theme.px(200))
        right = width - theme.px(8)
        label = canvas.create_text(
            x + theme.px(10),
            y + theme.px(5),
            text=text,
            anchor='nw',
            font=font,
            fill=colour,
            width=right - x - theme.px(20),
            tags=(tag,),
        )
        top, bottom = y, canvas.bbox(label)[3] + theme.px(5)
        fill = theme.ACCENT if selected else theme.GROUND
        box = _rounded(canvas, x, top, right, bottom, theme.px(6), fill=fill, outline='', tags=(tag,))
        canvas.tag_lower(box, label)
        if not selected:
            canvas.tag_bind(
                tag,
                '<Enter>',
                lambda event: (canvas.itemconfigure(box, fill=self.HOVER), canvas.configure(cursor='hand2')),
            )
            canvas.tag_bind(
                tag,
                '<Leave>',
                lambda event: (canvas.itemconfigure(box, fill=theme.GROUND), canvas.configure(cursor='')),
            )
        canvas.tag_bind(tag, '<Button-1>', lambda event: command())
        return bottom

    def draw(self):
        canvas = self.canvas
        canvas.delete('all')
        x, y = theme.px(10), theme.px(12)
        for number, (page, title) in enumerate(self.items):
            selected = page == self.current
            y = self._item(
                y,
                x,
                title,
                self.bold if selected else self.font,
                '#ffffff' if selected else theme.INK,
                f'page{number}',
                lambda p=page: self.on_page(p),
                selected,
            ) + theme.px(2)
            if selected and self.sections:
                top = y + theme.px(2)
                for index, (anchor, heading) in enumerate(self.sections):
                    active = anchor == self.active_section
                    y = self._item(
                        y,
                        x + theme.px(16),
                        heading,
                        self.small,
                        theme.ACCENT if active else theme.MUTED,
                        f'section{index}',
                        lambda a=anchor: self.on_section(a),
                    )
                canvas.create_line(x + theme.px(8), top, x + theme.px(8), y, fill=theme.LINE, width=theme.px(2))
                y += theme.px(8)
        canvas.configure(scrollregion=(0, 0, canvas.winfo_width(), y + theme.px(12)))

    def titles(self):
        """The visible words of the menu, for checks."""
        return [
            self.canvas.itemcget(item, 'text') for item in self.canvas.find_all() if self.canvas.type(item) == 'text'
        ]


class GuideWindow:
    """One window that shows the guide: contents on the left, the page on the right, search and Back."""

    def __init__(self, parent, open_in_browser=None):
        self.parent, self.open_in_browser = parent, open_in_browser
        self.page, self.history, self.images, self.links, self.page_sections = None, [], [], {}, []
        window = self.window = tk.Toplevel(parent)
        window.title('ADELA user guide')
        window.configure(background=theme.GROUND)
        window.geometry(f'{theme.px(1180)}x{theme.px(760)}')
        window.minsize(theme.px(560), theme.px(360))

        # The coloured bar at the top, as in the web guide.
        bar = tk.Frame(window, background=theme.ACCENT, padx=theme.px(16), pady=theme.px(8))
        bar.pack(fill='x')
        tk.Label(bar, text='ADELA', background=theme.ACCENT, foreground='#ffffff', font='AnvCardTitle').pack(
            side='left'
        )
        tk.Label(
            bar,
            text=f'User guide, version {automation.VERSION}',
            background=theme.ACCENT,
            foreground='#ffffff',
        ).pack(side='left', padx=(theme.px(8), theme.px(16)))
        self.back_button = ttk.Button(bar, text='Back', command=self.back, state='disabled')
        self.back_button.pack(side='left')
        self.query = tk.StringVar(master=window)
        entry = ttk.Entry(bar, textvariable=self.query, width=30)
        entry.pack(side='left', padx=(theme.px(12), theme.px(4)))
        entry.bind('<Return>', lambda event: self.find())
        self.search_entry = entry
        ttk.Button(bar, text='Search the guide', command=self.find).pack(side='left')
        ttk.Button(bar, text='Close', command=self.close).pack(side='right')
        if open_in_browser:
            ttk.Button(bar, text='Open in web browser', command=lambda: open_in_browser(self.page or 'README.md')).pack(
                side='right', padx=theme.px(6)
            )

        body = tk.Frame(window, background=theme.GROUND)
        body.pack(fill='both', expand=True)
        side = tk.Frame(body, background=theme.GROUND)
        side.pack(side='left', fill='y', padx=(theme.px(8), 0))
        self.pages = list(guide.PAGES)
        self.nav = _Nav(side, self.show, self.go_to_section)

        main = tk.Frame(body, background=theme.LINE, padx=1, pady=1)  # a thin border around the page, like a card
        main.pack(side='left', fill='both', expand=True, padx=(theme.px(8), theme.px(16)), pady=theme.px(14))
        self.text = tk.Text(
            main,
            wrap='word',
            relief='flat',
            borderwidth=0,
            padx=theme.px(28),
            pady=theme.px(20),
            background=theme.SURFACE,
            foreground=theme.INK,
            font='TkTextFont',
            cursor='arrow',
            highlightthickness=0,
            spacing1=2,
            spacing2=2,
            spacing3=2,
        )
        scroll = ttk.Scrollbar(main, orient='vertical', command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.text.pack(side='left', fill='both', expand=True)
        self.style_tags()
        # Read-only, but text can still be selected and copied.
        self.text.bind(
            '<Key>', lambda event: None if event.state & 4 and event.keysym.lower() in ('c', 'a') else 'break'
        )
        for sequence in ('<Prior>', '<Next>', '<Up>', '<Down>', '<Home>', '<End>'):
            self.text.bind(sequence, lambda event: None)
        window.bind('<Escape>', lambda event: self.close())
        window.bind('<Alt-Left>', lambda event: self.back())
        window.bind('<Control-f>', lambda event: entry.focus_set())
        window.protocol('WM_DELETE_WINDOW', self.close)

    def style_tags(self):
        base = tkfont.nametofont('TkTextFont', root=self.window)
        size = base.actual('size')
        family = base.actual('family')
        text = self.text
        text.tag_configure('h1', font=(family, size + 10, 'bold'), spacing3=theme.px(8))
        text.tag_configure('h2', font=(family, size + 5, 'bold'), spacing1=theme.px(10), spacing3=theme.px(4))
        text.tag_configure('h3', font=(family, size + 3, 'bold'), spacing1=theme.px(6))
        text.tag_configure('rule', font=(family, 1), background=LINE_COLOUR, spacing1=0, spacing2=0, spacing3=0)
        text.tag_configure('bold', font=(family, size, 'bold'))
        text.tag_configure('italic', font=(family, size, 'italic'))
        text.tag_configure('code', font=('Consolas', size), background=CODE_GROUND)
        text.tag_configure('kbd', font=('Consolas', size), background='#fafbfc', relief='raised', borderwidth=1)
        text.tag_configure(
            'quote',
            lmargin1=theme.px(16),
            lmargin2=theme.px(16),
            background=NOTE_GROUND,
            lmargincolor=theme.ACCENT,
        )
        text.tag_configure('pager', font=(family, size + 1, 'bold'), spacing1=theme.px(10), justify='left')
        text.tag_configure('pager-next', justify='right')
        text.tag_configure('muted', foreground=theme.MUTED)
        for level in (1, 2, 3):
            text.tag_configure(f'indent{level}', lmargin1=theme.px(14 * level), lmargin2=theme.px(14 * level + 14))
        text.tag_configure('link', foreground=theme.ACCENT, underline=True)
        text.tag_configure('found', background=MARK)
        text.tag_configure('result', lmargin1=theme.px(14), lmargin2=theme.px(14))
        text.tag_raise('link')
        text.tag_bind('link', '<Enter>', lambda event: text.configure(cursor='hand2'))
        text.tag_bind('link', '<Leave>', lambda event: text.configure(cursor='arrow'))

    # links and pictures
    def link_tag(self, href, page):
        name = f'link{len(self.links)}'
        self.links[name] = resolve(href, page)
        self.text.tag_bind(name, '<Button-1>', lambda event, n=name: self.follow(n))
        return name

    def follow(self, name):
        target = self.links.get(name)
        if not target:
            return
        if target[0] == 'page':
            self.show(target[1], target[2])
        elif target[0] == 'web':
            webbrowser.open(target[1])
        elif Path(target[1]).exists():
            webbrowser.open(Path(target[1]).as_uri())

    def picture(self, src, alt, page):
        path = (guide.source_path(page).parent / src).resolve()
        if Image is not None and path.is_file():
            try:
                image = Image.open(path)
                widest = theme.px(PICTURE_WIDTH)
                room = self.text.winfo_width() - theme.px(48)  # the page's own width, once the window is shown
                if room > theme.px(240):
                    widest = min(widest, room)
                if image.width > widest:
                    image = image.resize((widest, round(image.height * widest / image.width)))
                photo = ImageTk.PhotoImage(image, master=self.window)
                self.images.append(photo)
                if not self.text.get('1.0', 'end-1c').endswith('\n'):
                    self.text.insert('end', '\n')
                self.text.image_create('end', image=photo)
                self.text.insert('end', '\n')
                if alt:
                    self.text.insert('end', alt + '\n', ('muted', 'italic'))
                return
            except (OSError, ValueError, tk.TclError):
                pass
        self.text.insert('end', f'[Picture: {alt}]' if alt else '[Picture]', ('muted', 'italic'))

    # pages
    def show(self, page='README.md', section=None, remember=True):
        if page not in guide.PAGES:
            page = 'README.md'
        if remember and self.page is not None:
            self.history.append(self.page)
        self.page = page
        self.window.update_idletasks()
        self.render(page)
        self.nav.set([(p, page_title(p)) for p in self.pages], page, self.page_sections, section)
        self.window.title(f'{page_title(page)} - ADELA user guide')
        self.go_to(section)
        self.back_button.configure(state='normal' if self.history else 'disabled')
        self.window.deiconify()
        self.window.lift()
        return self

    def render(self, page):
        text = self.text
        for name in self.links:
            text.tag_delete(name)
        self.links, self.images = {}, []
        for mark in [m for m in text.mark_names() if m.startswith('section-')]:
            text.mark_unset(mark)
        text.delete('1.0', 'end')
        body = guide.render(guide.source_path(page).read_text(encoding='utf-8'))
        self.page_sections = guide._contents(body)
        renderer = _Renderer(self, page)
        renderer.feed(body)
        renderer.close()
        self.pager(page)

    def pager(self, page):
        """Previous and Next at the end of the page, as in the web guide."""
        index = self.pages.index(page)
        text = self.text
        text.insert('end', '\n', ('rule',))
        for step, label, extra in ((-1, '\u2190 Previous: ', ()), (1, 'Next: ', ('pager-next',))):
            other = index + step
            if 0 <= other < len(self.pages):
                name = f'link{len(self.links)}'
                self.links[name] = ('page', self.pages[other], None)
                text.tag_bind(name, '<Button-1>', lambda event, n=name: self.follow(n))
                words = label + page_title(self.pages[other]) + (' \u2192' if step > 0 else '')
                text.insert('end', '\n' + words, ('pager', 'link', name) + extra)
        text.insert(
            'end', '\n\nThis guide is stored on your computer and works without an internet connection.\n', ('muted',)
        )

    def go_to(self, section):
        mark = f'section-{section}' if section else None
        if mark and mark in self.text.mark_names():
            self.text.yview(mark)
        else:
            self.text.yview_moveto(0)

    def sections(self):
        return sorted(m[len('section-') :] for m in self.text.mark_names() if m.startswith('section-'))

    def back(self):
        if self.history:
            self.show(self.history.pop(), remember=False)

    def go_to_section(self, section):
        """A section chosen in the side menu: scroll to it and mark it there."""
        self.go_to(section)
        self.nav.set(self.nav.items, self.page, self.page_sections, section)

    def find(self):
        """List the pages that mention the search words; choosing one opens it with the words marked."""
        query = self.query.get().strip()
        if not query:
            return []
        results = search(query)
        if self.page is not None:
            self.history.append(self.page)
        self.page = None
        text = self.text
        for name in self.links:
            text.tag_delete(name)
        self.links, self.images = {}, []
        text.delete('1.0', 'end')
        text.insert('end', f'Search: {query}\n', ('h2',))
        if not results:
            text.insert('end', '\nNo page of the guide mentions all of these words. Try fewer or other words.\n')
        for page, snippet in results:
            name = f'link{len(self.links)}'
            self.links[name] = ('page', page, None)
            text.tag_bind(name, '<Button-1>', lambda event, p=page: self.show_found(p, query))
            text.insert('end', '\n' + page_title(page) + '\n', ('link', name, 'bold'))
            text.insert('end', '\u2026' + snippet + '\u2026\n', ('result', 'muted'))
        self.nav.set([(p, page_title(p)) for p in self.pages], None, [])
        self.back_button.configure(state='normal' if self.history else 'disabled')
        return results

    def show_found(self, page, query):
        self.show(page, remember=False)
        first = None
        for word in query.split():
            start = '1.0'
            while True:
                count = tk.IntVar(master=self.window)
                at = self.text.search(word, start, 'end', nocase=True, count=count)
                if not at:
                    break
                end = f'{at}+{count.get()}c'
                self.text.tag_add('found', at, end)
                first = first or at
                start = end
        if first:
            self.text.see(first)

    def close(self):
        try:
            self.window.destroy()
        except tk.TclError:
            pass

    def exists(self):
        try:
            return bool(self.window.winfo_exists())
        except tk.TclError:
            return False
