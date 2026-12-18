"""Move a target's start or end by dragging its edge on the Review or Guided waveform.

The edge follows the mouse and the Start and End boxes follow the edge, so typing seconds is optional. On
release the new boundaries are applied to all tiers, exactly as Apply boundaries does. The same rules hold:
an edge cannot pass the start of the previous interval or the end of the next one, and the first and last
intervals keep their outer edges, so a drag never removes an interval.
"""

import waveform

GRAB_PIXELS = 8
STEP = 0.001  # boundaries move in whole milliseconds
CURSOR = 'sb_h_double_arrow'


class BoundaryDragMixin:
    def init_boundary_drag(self):
        self.drag = None

    def bind_boundary_drag(self, canvas):
        canvas.bind('<Motion>', lambda e: self.drag_hover(canvas, e), add='+')
        canvas.bind('<ButtonPress-1>', lambda e: self.drag_start(canvas, e), add='+')
        canvas.bind('<B1-Motion>', lambda e: self.drag_move(canvas, e), add='+')
        canvas.bind('<ButtonRelease-1>', lambda e: self.drag_end(canvas, e), add='+')

    def drag_view(self, canvas):
        for view in getattr(self, 'wave_views', []) or []:
            if view is not None and view.canvas is canvas:
                return view
        return None

    def drag_times(self):
        """The start and end shown in the form, or the stored ones while the boxes hold no number."""
        row = self.rows[self.focused_index]
        try:
            return float(self.vars['start'].get()), float(self.vars['end'].get())
        except ValueError:
            return row['start'], row['end']

    def drag_ready(self):
        return (
            self.run is not None
            and self.focused_index is not None
            and self.focused_index < len(self.rows)
            and not self.praat_active()
        )

    def drag_edge_at(self, canvas, x):
        view = self.drag_view(canvas)
        if view is None or not self.drag_ready():
            return None
        start, end = self.drag_times()
        distance = {'start': abs(view.x(start) - x), 'end': abs(view.x(end) - x)}
        edge = min(distance, key=distance.get)
        if distance[edge] > GRAB_PIXELS or self.drag_limits(edge) is None:
            return None
        return edge

    def drag_limits(self, edge):
        """The range an edge may move in, or None when the edge is fixed (outer edges of the excerpt)."""
        index, rows = self.focused_index, self.rows
        start, end = self.drag_times()
        if edge == 'start':
            if index == 0:
                return None
            return rows[index - 1]['start'] + STEP, end - STEP
        if index == len(rows) - 1:
            return None
        return start + STEP, rows[index + 1]['end'] - STEP

    def drag_hover(self, canvas, event):
        if self.drag is None:
            canvas.configure(cursor=CURSOR if self.drag_edge_at(canvas, event.x) else '')

    def drag_start(self, canvas, event):
        edge = self.drag_edge_at(canvas, event.x)
        if edge is None:
            return
        view = self.drag_view(canvas)
        self.drag = dict(edge=edge, a=view.a, b=view.b, canvas=canvas, moved=False)

    def drag_move(self, canvas, event):
        if self.drag is None or canvas is not self.drag['canvas']:
            return
        view = self.drag_view(canvas)
        a, b = self.drag['a'], self.drag['b']
        t = a + (b - a) * min(max(event.x, 0), view.w) / view.w
        low, high = self.drag_limits(self.drag['edge'])
        t = round(min(max(t, low, a), high, b) / STEP) * STEP
        self.vars[self.drag['edge']].set(f'{t:.3f}')
        self.drag['moved'] = True
        start, end = self.drag_times()
        self.wave_views = [
            waveform.draw_interval(c, self.samples, self.rate, a, b, start, end) for c in self.drag_canvases()
        ]

    def drag_end(self, canvas, event):
        drag, self.drag = self.drag, None
        if drag is None:
            return
        canvas.configure(cursor='')
        if drag['moved']:
            self.boundaries()

    def drag_canvases(self):
        return [c for c in (getattr(self, 'canvas', None), getattr(self, 'guided_canvas', None)) if c is not None]
