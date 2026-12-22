// SPDX-License-Identifier: Apache-2.0
// The System UI as agl-compositor's shell client. Linked into ivx-system-ui, whose own
// sources do not know the compositor: without agl_shell, or on another platform than
// Wayland, this does nothing.
//
// The System UI's window becomes the background of the output and has its size from
// the compositor. Applications are not activated here: which one is shown, and where,
// is the System UI's to decide (IVX-HMI, UI-P07).
//
// It reports on stdout, for the image's tests:
//   agl-shell: bound version N
//   agl-shell: ready OUTPUT WxH          the first frame is on the screen
//   agl-shell: app ID started|terminated|activated|deactivated
#include <QGuiApplication>
#include <QQuickWindow>
#include <QScreen>
#include <QTimer>
#include <QtGui/qpa/qplatformnativeinterface.h>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <wayland-client.h>

#include "agl-shell-client-protocol.h"

namespace {

struct Compositor : QObject {
    agl_shell* shell = nullptr;
    wl_display* display = nullptr;
    int answer = -1;  // bound_ok 1, bound_fail 0
    bool placed = false;

    static void say(const char* text) { std::printf("agl-shell: %s\n", text); std::fflush(stdout); }

    static void onOk(void* self, agl_shell*) { static_cast<Compositor*>(self)->answer = 1; }
    static void onFail(void* self, agl_shell*) { static_cast<Compositor*>(self)->answer = 0; }
    static void onState(void*, agl_shell*, const char* id, uint32_t state) {
        static const char* const names[] = {"started", "terminated", "activated", "deactivated"};
        std::printf("agl-shell: app %s %s\n", id, state < 4 ? names[state] : "?");
        std::fflush(stdout);
    }
    static void onOutput(void*, agl_shell*, const char*, const char*) {}
    static void onGlobal(void* data, wl_registry* registry, uint32_t name, const char* interface, uint32_t version) {
        auto* self = static_cast<Compositor*>(data);
        if (std::strcmp(interface, agl_shell_interface.name) != 0 || version < 3) return;
        static const agl_shell_listener listener = {onOk, onFail, onState, onOutput};
        const uint32_t use = std::min(version, 4u);  // up to here the events are the four above
        self->shell = static_cast<agl_shell*>(wl_registry_bind(registry, name, &agl_shell_interface, use));
        agl_shell_add_listener(self->shell, &listener, self);
        std::printf("agl-shell: bound version %u of %u\n", use, version);
        std::fflush(stdout);
    }
    static void onGone(void*, wl_registry*, uint32_t) {}

    // One shell client only: a second one ends here, and says so.
    bool bind() {
        auto* native = QGuiApplication::platformNativeInterface();
        display = static_cast<wl_display*>(native->nativeResourceForIntegration("display"));
        if (!display) return false;
        static const wl_registry_listener listener = {onGlobal, onGone};
        auto* registry = wl_display_get_registry(display);
        wl_registry_add_listener(registry, &listener, this);
        wl_display_roundtrip(display);
        wl_registry_destroy(registry);
        if (!shell) return false;
        while (answer < 0 && wl_display_dispatch(display) != -1) {}
        if (answer == 1) return true;
        say("refused: another shell client has the compositor");
        std::exit(1);
    }

    void place(QQuickWindow* window) {
        auto* native = QGuiApplication::platformNativeInterface();
        auto* surface = static_cast<wl_surface*>(native->nativeResourceForWindow("surface", window));
        auto* output = static_cast<wl_output*>(native->nativeResourceForScreen("output", window->screen()));
        if (!surface || !output) return say("the window has no surface or no output");
        agl_shell_set_background(shell, surface, output);
        QObject::connect(window, &QQuickWindow::frameSwapped, this, [this, window] {
            agl_shell_ready(shell);  // the compositor shows the shell from now on
            wl_display_flush(display);
            std::printf("agl-shell: ready %s %dx%d\n", qPrintable(window->screen()->name()), window->width(), window->height());
            std::fflush(stdout);
        }, Qt::ConnectionType(Qt::QueuedConnection | Qt::SingleShotConnection));
    }

    bool eventFilter(QObject* object, QEvent* event) override {
        if (!placed && event->type() == QEvent::Show)
            if (auto* window = qobject_cast<QQuickWindow*>(object); window && !window->transientParent()) {
                placed = true;
                window->setFlag(Qt::FramelessWindowHint);
                // The surface exists when show() has returned.
                QTimer::singleShot(0, this, [this, window] { place(window); });
            }
        return false;
    }
};

void start() {
    if (!QGuiApplication::platformName().startsWith(QLatin1String("wayland"))) return;
    auto* compositor = new Compositor;
    if (!compositor->bind()) {
        delete compositor;
        return;
    }
    compositor->setParent(qApp);
    qApp->installEventFilter(compositor);
}

}  // namespace

Q_COREAPP_STARTUP_FUNCTION(start)
