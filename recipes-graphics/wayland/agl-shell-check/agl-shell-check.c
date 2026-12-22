/* SPDX-License-Identifier: Apache-2.0
 * Checks agl_shell.app_geometry (version 12) on a running agl-compositor. One process with two
 * connections: the shell client, and an application whose window it floats, moves and resizes. */
#define _GNU_SOURCE
#include <errno.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>

#include "agl-shell-client-protocol.h"
#include "xdg-shell-client-protocol.h"

struct conn {
	struct wl_display *display;
	struct wl_registry *registry;
	struct wl_compositor *compositor;
	struct wl_shm *shm;
	struct xdg_wm_base *wm;
	struct wl_output *output;
	struct agl_shell *shell;
	uint32_t shell_name, shell_version, ext_name;
	int doas;
	int bound;		/* 1 ok, -1 refused */
};

struct window {
	struct conn *c;
	struct wl_surface *surface;
	struct xdg_surface *xdg;
	struct xdg_toplevel *top;
	int width, height;	/* drawn */
	int want_w, want_h;	/* from the last configure */
	bool obey, configured;
	int slow;		/* commits at the old size before the new one */
};

struct geo { char app[64]; int x, y, w, h; };
static struct geo events[256];
static int n_events, failed, passed;

static void pong(void *d, struct xdg_wm_base *wm, uint32_t serial) { (void)d; xdg_wm_base_pong(wm, serial); }
static const struct xdg_wm_base_listener wm_listener = { pong };

static void bound_ok(void *d, struct agl_shell *s) { (void)s; ((struct conn *)d)->bound = 1; }
static void bound_fail(void *d, struct agl_shell *s) { (void)s; ((struct conn *)d)->bound = -1; }
static void app_state(void *d, struct agl_shell *s, const char *id, uint32_t state)
{ (void)d; (void)s; (void)id; (void)state; }
static void on_output(void *d, struct agl_shell *s, const char *id, const char *o)
{ (void)d; (void)s; (void)id; (void)o; }
static void app_geometry(void *d, struct agl_shell *s, const char *id, int32_t x, int32_t y, int32_t w, int32_t h)
{
	(void)d; (void)s;
	struct geo *g = &events[n_events++ % 256];
	snprintf(g->app, sizeof g->app, "%s", id);
	g->x = x; g->y = y; g->w = w; g->h = h;
}
static const struct agl_shell_listener shell_listener = {
	bound_ok, bound_fail, app_state, on_output, app_geometry };

static void doas_done(void *d, struct agl_shell_ext *e, uint32_t status)
{ (void)e; ((struct conn *)d)->doas = status == AGL_SHELL_EXT_DOAS_SHELL_CLIENT_STATUS_SUCCESS ? 1 : -1; }
static const struct agl_shell_ext_listener ext_listener = { doas_done };

static void add(void *data, struct wl_registry *r, uint32_t name, const char *i, uint32_t v)
{
	struct conn *c = data;
	if (!strcmp(i, "wl_compositor")) c->compositor = wl_registry_bind(r, name, &wl_compositor_interface, 4);
	else if (!strcmp(i, "wl_shm")) c->shm = wl_registry_bind(r, name, &wl_shm_interface, 1);
	else if (!strcmp(i, "wl_output") && !c->output) c->output = wl_registry_bind(r, name, &wl_output_interface, 1);
	else if (!strcmp(i, "xdg_wm_base")) {
		c->wm = wl_registry_bind(r, name, &xdg_wm_base_interface, 1);
		xdg_wm_base_add_listener(c->wm, &wm_listener, c);
	} else if (!strcmp(i, "agl_shell")) { c->shell_name = name; c->shell_version = v; }
	else if (!strcmp(i, "agl_shell_ext")) c->ext_name = name;
}
static void gone(void *d, struct wl_registry *r, uint32_t n) { (void)d; (void)r; (void)n; }
static const struct wl_registry_listener reg_listener = { add, gone };

static struct conn *conns[8];

static struct conn *join(void)
{
	struct conn *c = calloc(1, sizeof *c);
	c->display = wl_display_connect(NULL);
	if (!c->display) { fprintf(stderr, "no compositor\n"); exit(2); }
	c->registry = wl_display_get_registry(c->display);
	wl_registry_add_listener(c->registry, &reg_listener, c);
	wl_display_roundtrip(c->display);
	for (int i = 0; i < 8; i++) if (!conns[i]) { conns[i] = c; break; }
	return c;
}

static void leave(struct conn *c)
{
	for (int i = 0; i < 8; i++) if (conns[i] == c) conns[i] = NULL;
	wl_display_disconnect(c->display);
}

static double now(void)
{ struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }

/* Serve every connection for so long. */
static void run(double seconds)
{
	double end = now() + seconds;
	while (now() < end) {
		struct pollfd p[8]; struct conn *who[8]; int n = 0;
		for (int i = 0; i < 8; i++) if (conns[i]) {
			while (wl_display_prepare_read(conns[i]->display)) wl_display_dispatch_pending(conns[i]->display);
			wl_display_flush(conns[i]->display);
			p[n] = (struct pollfd){ wl_display_get_fd(conns[i]->display), POLLIN, 0 }; who[n++] = conns[i];
		}
		poll(p, n, 20);
		for (int i = 0; i < n; i++) {
			if (p[i].revents) wl_display_read_events(who[i]->display); else wl_display_cancel_read(who[i]->display);
			if (wl_display_dispatch_pending(who[i]->display) < 0) {
				fprintf(stderr, "connection lost: %s\n", strerror(wl_display_get_error(who[i]->display)));
				exit(2);
			}
		}
	}
}

static void draw(struct window *w, int width, int height, uint32_t colour)
{
	size_t size = (size_t)width * height * 4;
	int fd = memfd_create("check", 0);
	if (fd < 0 || ftruncate(fd, size)) exit(2);
	uint32_t *px = mmap(NULL, size, PROT_WRITE, MAP_SHARED, fd, 0);
	for (size_t i = 0; i < size / 4; i++) px[i] = colour;
	munmap(px, size);
	struct wl_shm_pool *pool = wl_shm_create_pool(w->c->shm, fd, size);
	struct wl_buffer *b = wl_shm_pool_create_buffer(pool, 0, width, height, width * 4, WL_SHM_FORMAT_XRGB8888);
	wl_shm_pool_destroy(pool); close(fd);
	wl_surface_attach(w->surface, b, 0, 0);
	wl_surface_damage(w->surface, 0, 0, width, height);
	wl_surface_commit(w->surface);
	w->width = width; w->height = height;
}

static void configure(void *d, struct xdg_surface *x, uint32_t serial)
{
	struct window *w = d;
	xdg_surface_ack_configure(x, serial);
	w->configured = true;
	int nw = w->obey && w->want_w ? w->want_w : w->width, nh = w->obey && w->want_h ? w->want_h : w->height;
	for (; w->slow > 0; w->slow--) draw(w, w->width, w->height, 0x00f07a3a);
	draw(w, nw, nh, 0x003a7af0);
}
static const struct xdg_surface_listener xdg_listener = { configure };
static void top_configure(void *d, struct xdg_toplevel *t, int32_t w, int32_t h, struct wl_array *s)
{ (void)t; (void)s; ((struct window *)d)->want_w = w; ((struct window *)d)->want_h = h; }
static void top_close(void *d, struct xdg_toplevel *t) { (void)d; (void)t; }
static const struct xdg_toplevel_listener top_listener = { .configure = top_configure, .close = top_close };

static struct window *window(struct conn *c, const char *app, int w, int h)
{
	struct window *win = calloc(1, sizeof *win);
	win->c = c; win->width = w; win->height = h; win->obey = true;
	win->surface = wl_compositor_create_surface(c->compositor);
	win->xdg = xdg_wm_base_get_xdg_surface(c->wm, win->surface);
	xdg_surface_add_listener(win->xdg, &xdg_listener, win);
	win->top = xdg_surface_get_toplevel(win->xdg);
	xdg_toplevel_add_listener(win->top, &top_listener, win);
	xdg_toplevel_set_app_id(win->top, app);
	return win;
}

static void bind_shell(struct conn *c, uint32_t version)
{
	c->shell = wl_registry_bind(c->registry, c->shell_name, &agl_shell_interface, version);
	agl_shell_add_listener(c->shell, &shell_listener, c);
	while (!c->bound && wl_display_dispatch(c->display) >= 0) {}
	if (c->bound < 0) { fprintf(stderr, "agl_shell is held by another client\n"); exit(2); }
}

/* Exactly these events since the last call, for the app; n < 0: at least one, and the last is this. */
static void expect(const char *what, const char *app, int n, int x, int y, int w, int h)
{
	run(0.4);
	int wrong = 0;
	struct geo *last = n_events ? &events[n_events - 1] : NULL;
	if (n >= 0 && n_events != n) wrong = 1;
	if (n < 0 && !n_events) wrong = 1;
	if (n && last && (strcmp(last->app, app) || last->x != x || last->y != y || last->w != w || last->h != h)) wrong = 1;
	printf("%s %s: %d event(s)", wrong ? "FAIL" : "PASS", what, n_events);
	for (int i = 0; i < n_events && i < 6; i++)
		printf(" %s=%d,%d %dx%d", events[i].app, events[i].x, events[i].y, events[i].w, events[i].h);
	if (wrong && n) printf("; want %d: %s=%d,%d %dx%d", n, app, x, y, w, h);
	printf("\n");
	wrong ? failed++ : passed++;
	n_events = 0;
}

int main(int argc, char **argv)
{
	uint32_t version = argc > 1 ? atoi(argv[1]) : 12;
	const char *A = "check.a", *B = "check.b";
	int one = version >= 12;	/* below version 12 nothing may arrive */
	setvbuf(stdout, NULL, _IOLBF, 0);

	struct conn *sc = join(), *ac = join();
	printf("agl_shell offered at %u, bound at %u\n", sc->shell_version, version);
	if (sc->shell_version < version) { printf("FAIL version %u not offered\n", version); return 1; }
	bind_shell(sc, version);
	struct window *bg = window(sc, "check.shell", 1280, 400);
	wl_surface_commit(bg->surface);
	agl_shell_set_background(sc->shell, bg->surface, sc->output);
	run(0.5);
	agl_shell_ready(sc->shell);
	run(0.5);
	expect("a background is not reported", A, 0, 0, 0, 0, 0);

	agl_shell_set_app_position(sc->shell, A, 5, 5);
	expect("a move of an app that does not run", A, 0, 0, 0, 0, 0);

	agl_shell_set_app_float(sc->shell, A, 910, 64);
	wl_display_flush(sc->display);
	run(0.1);
	struct window *a = window(ac, A, 370, 336);
	wl_surface_commit(a->surface);
	expect("first map at set_app_float's place", A, one, 910, 64, 370, 336);

	agl_shell_set_app_position(sc->shell, A, 800, 20);
	expect("a move", A, one, 800, 20, 370, 336);
	agl_shell_set_app_position(sc->shell, A, 800, 20);
	expect("a move to the same place is answered", A, one, 800, 20, 370, 336);

	agl_shell_set_app_scale(sc->shell, A, 64, 48);
	expect("a resize, on the commit that takes it", A, one, 800, 20, 64, 48);
	agl_shell_set_app_scale(sc->shell, A, 64, 48);
	expect("a resize to the same size is answered", A, one, 800, 20, 64, 48);

	a->slow = 2;
	agl_shell_set_app_scale(sc->shell, A, 370, 336);
	expect("commits at the old size first are no answer", A, one, 800, 20, 370, 336);

	draw(a, 370, 336, 0x0000ff00);
	expect("a commit that changes nothing", A, 0, 0, 0, 0, 0);
	draw(a, 300, 300, 0x0000ff00);
	expect("the app changes its size by itself", A, one, 800, 20, 300, 300);

	a->obey = false;
	agl_shell_set_app_scale(sc->shell, A, 200, 100);
	expect("a size the app does not take", A, 0, 0, 0, 0, 0);
	a->obey = true;
	agl_shell_set_app_scale(sc->shell, A, 300, 300);
	expect("back to the size it kept", A, one, 800, 20, 300, 300);

	struct conn *dc = join();
	struct window *b = window(dc, B, 100, 100);
	wl_surface_commit(b->surface);
	run(0.3);
	agl_shell_set_app_position(sc->shell, B, 1, 1);
	agl_shell_set_app_scale(sc->shell, B, 50, 50);
	expect("move and resize of an app that is not floating", B, 0, 0, 0, 0, 0);

	agl_shell_deactivate_app(sc->shell, A);
	expect("hiding", A, 0, 0, 0, 0, 0);
	agl_shell_set_app_position(sc->shell, A, 700, 30);
	expect("a move while hidden is not applied", A, 0, 0, 0, 0, 0);
	agl_shell_activate_app(sc->shell, A, sc->output);
	/* set_app_float's place, not the last one: agl-compositor does not keep set_app_position's */
	expect("shown again", A, one, 910, 64, 300, 300);

	agl_shell_set_app_float(sc->shell, B, 100, 50);
	run(0.4);
	agl_shell_activate_app(sc->shell, B, sc->output);
	run(0.4);
	printf("NOTE a running application made floating: %d event(s)", n_events);
	for (int i = 0; i < n_events && i < 6; i++)
		printf(" %s=%d,%d %dx%d", events[i].app, events[i].x, events[i].y, events[i].w, events[i].h);
	printf("\n");
	n_events = 0;
	leave(dc);
	run(0.3);
	n_events = 0;

	struct conn *ec = join();
	if (one && ec->ext_name) {
		struct agl_shell_ext *ext = wl_registry_bind(ec->registry, ec->ext_name, &agl_shell_ext_interface, 1);
		agl_shell_ext_add_listener(ext, &ext_listener, ec);
		agl_shell_ext_doas_shell_client(ext);
		while (!ec->doas && wl_display_dispatch(ec->display) >= 0) {}
		bind_shell(ec, version);
		expect("a second client learns what is on the screen", A, 1, 910, 64, 300, 300);
		agl_shell_set_app_position(ec->shell, A, 600, 10);
		expect("both clients are told of its move", A, 2, 600, 10, 300, 300);
	}
	leave(ec);

	leave(ac);
	run(0.4); n_events = 0;
	agl_shell_set_app_float(sc->shell, A, 910, 64);
	run(0.1);
	ac = join();
	a = window(ac, A, 370, 336);
	wl_surface_commit(a->surface);
	expect("the same app started again", A, one, 910, 64, 370, 336);
	printf("%d passed, %d failed\n", passed, failed);
	if (argc > 2) { printf("holding\n"); run(atof(argv[2])); }
	return failed ? 1 : 0;
}
