// The air hockey scene as a program with its own window: the room on the left,
// and what the observer sees on the right. It does the same as the first two
// pictures of docs/air-hockey, whose page.js has the same steps.
#include "motion.hpp"
#include "pictures.hpp"
#include "room.hpp"

#include "threepp/materials/SpriteMaterial.hpp"
#include "threepp/objects/TextOverlay.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <iostream>

#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>

#ifdef _WIN32
#include <windows.h>
#endif

using namespace threepp;
using motion::Vec2;
using motion::Vec3;

namespace {

    constexpr float outsideShare = 0.6f;// of the window's width
    constexpr double sphereTime = 3.14159265358979;// s for each metre of distance, as on the page
    constexpr double tiltedTime = 1.7;
    constexpr double dotStep = 0.5;// s between the dots on the light curves
    constexpr int steps = 48;      // straight pieces in each curve
    constexpr std::array<int, 5> slowness{1, 2, 3, 5, 10};

    Vector3 vector(const Vec3& v) { return {static_cast<float>(v[0]), static_cast<float>(v[1]), static_cast<float>(v[2])}; }

    /// Text with numbers in it, as with printf.
    template<class... Values>
    std::string text(const char* format, Values... values) {
        char buffer[200];
        std::snprintf(buffer, sizeof buffer, format, values...);
        return buffer;
    }

    /// Line segments or dots on their way to the graphics card.
    struct Numbers {
        std::vector<float> values;

        void add(const Vec3& p) {
            for (const double v : p) values.push_back(static_cast<float>(v));
        }
        void curve(const std::vector<Vec3>& points) {
            for (std::size_t i = 1; i < points.size(); i++) {
                add(points[i - 1]);
                add(points[i]);
            }
        }
        [[nodiscard]] int segments() const { return static_cast<int>(values.size() / 6); }
    };

    enum class Curves { None,
                        Figure6,
                        Figure7 };

    /// What one setup remembers while the other one is shown.
    struct Setup {
        double tableScale;
        Curves curves;
        float azimuth, elevation;
        float zoom = 1;
    };

    class Program {
    public:
        explicit Program(Canvas& canvas)
            : canvas_(canvas), renderer_(canvas), room_(renderer_, floorboards(1024), playingField(1024)) {
            writeLabels();
            room_.setArrow(Room::Gravity, std::nullopt);// for the ball, which only the page has
            arrange();
            listen();
        }

        /// Draws one frame after another until the window closes. Drawing at every
        /// chance would keep the graphics chip busy all the time and slow down the
        /// rest of the computer. So there are at most 30 frames a second, fewer when
        /// one takes long, and hardly any when nothing moves.
        void run() {
            using std::chrono::duration;
            using std::chrono::steady_clock;
            double cost = 0;// of a frame, in s, smoothed
            while (true) {
                const auto start = steady_clock::now();
                stale_ = false;
                if (!canvas_.animateOnce([this] { frame(); })) return;
                cost += 0.2 * (duration<double>(steady_clock::now() - start).count() - cost);
                auto* window = static_cast<GLFWwindow*>(canvas_.windowPtr());
                while (!glfwWindowShouldClose(window)) {
                    const bool minimised = glfwGetWindowAttrib(window, GLFW_ICONIFIED) != 0;
                    // Once a second is enough to repair a window that was covered.
                    const double wait = (playing_ || stale_) && !minimised ? std::clamp(1.5 * cost, 1 / 30., 1 / 15.) : 1.;
                    const double left = wait - duration<double>(steady_clock::now() - start).count();
                    if (left <= 0.001) break;
                    glfwWaitEventsTimeout(left);// returns early at a key or the mouse
                }
            }
        }

    private:
        void frame() {
            const auto now = std::chrono::steady_clock::now();
            const double passed = std::chrono::duration<double>(now - last_).count();
            last_ = now;
            if (playing_) time_ = std::fmod(time_ + std::min(0.2, passed) / slowness[slow_], period());
            draw();
        }

        // --- The two setups: how the puck moves ---

        Setup& setup() { return hitting_ ? hit_ : watch_; }
        [[nodiscard]] double period() const { return game_ ? game_->duration : motion::period(path_, size_); }
        [[nodiscard]] Vec3 centre() const { return game_ ? motion::playerTableCentre(size_) : motion::tableCentre(eyeHeight_, size_); }

        [[nodiscard]] motion::Puck puckAt(double t) const {
            if (held_) return {*held_, {0, 0}};
            if (!game_) return motion::puck(path_, t, size_);
            const auto& round = game_->roundAt(t);
            return round.at(t - round.from);
        }

        [[nodiscard]] Vec3 onTable(const Vec2& p, double height = 0) const { return motion::add(centre(), {p[0], p[1], height}); }

        void arrange() {
            size_ = motion::table(setup().tableScale);
            game_.reset();
            if (hitting_) game_.emplace(size_, expects_);
            time_ = std::fmod(time_, period());
            held_.reset();
            const double eyes = hitting_ ? motion::playerEyeHeight : eyeHeight_;
            room_.arrange(static_cast<float>(eyes),
                          {static_cast<float>(size_.scale), static_cast<float>(size_.halfWidth), static_cast<float>(size_.halfLength), static_cast<float>(size_.height)},
                          vector(centre()), hitting_ ? Room::Playing : Room::Watching,
                          {static_cast<float>(motion::upperArm), static_cast<float>(motion::forearm), static_cast<float>(motion::armHeight)});
        }

        void choose(bool hitting) {
            if (hitting == hitting_) return;
            hitting_ = hitting;
            time_ = 0;
            arrange();
        }

        /// Seconds until the puck changes direction.
        [[nodiscard]] double untilBounce(const Vec2& velocity) const {
            double longest = period();
            if (game_) {
                const auto& round = game_->roundAt(time_);
                longest = std::min(longest, round.from + round.duration - 0.002 - time_);
            }
            for (double t = 0.005; t < longest; t += 0.005) {
                const auto later = puckAt(time_ + t).velocity;
                if (later[0] * velocity[0] < 0 || later[1] * velocity[1] < 0 || (later[0] == 0 && later[1] == 0)) return t;
            }
            return std::max(0., longest);
        }

        // --- What moves in the scene ---

        void updateFan(const Vec3& point) {
            Numbers thin, thick, dots;
            if (setup().curves != Curves::None) {
                const bool sphere = setup().curves == Curves::Figure6;
                const double duration = (sphere ? sphereTime : tiltedTime) * motion::norm(point);
                const auto velocities = motion::fan(sphere ? motion::Plane::Normal : motion::Plane::Vertical, point);
                for (std::size_t i = 0; i < velocities.size(); i++) {
                    std::vector<Vec3> curve;
                    for (int k = 0; k <= steps; k++) curve.push_back(motion::geodesic(point, velocities[i], duration * k / steps));
                    (i % 9 == 0 ? thick : thin).curve(curve);
                    for (double t = dotStep; t <= duration; t += dotStep) {
                        dots.add(motion::geodesic(point, velocities[i], t));
                        dots.values.push_back(static_cast<float>(i));
                    }
                }
            }
            room_.setLine(Room::Thin, thin.values.data(), thin.segments());
            room_.setLine(Room::Thick, thick.values.data(), thick.segments());
            room_.setFanDots(dots.values.data(), static_cast<int>(dots.values.size() / 4));
        }

        /// The puck's real path ahead, and the one that would look straight and steady.
        void updatePaths(const Vec3& point, const Vec3& velocity) {
            Numbers real, steady, realDots, steadyDots;
            if (paths_ && motion::norm(velocity) > 1e-9) {
                // Drawn just above the table, moved along the line of sight so that it looks the same.
                const auto straight = [&](double t) { return motion::scale(motion::add(point, motion::scale(velocity, t)), 0.985); };
                const auto seen = [&](double t) { return motion::scale(motion::geodesic(point, velocity, t), 0.985); };
                const double time = untilBounce({velocity[0], velocity[1]});
                real.curve({straight(0), straight(time)});
                std::vector<Vec3> curve;
                for (int i = 0; i <= 40; i++) curve.push_back(seen(time * i / 40));
                steady.curve(curve);
                for (double t = 0.05; t <= time; t += 0.05) {
                    realDots.add(straight(t));
                    steadyDots.add(seen(t));
                }
            }
            room_.setLine(Room::Real, real.values.data(), real.segments());
            room_.setLine(Room::Steady, steady.values.data(), steady.segments());
            room_.setBeads(Room::RealBeads, realDots.values.data(), static_cast<int>(realDots.values.size() / 3));
            room_.setBeads(Room::SteadyBeads, steadyDots.values.data(), static_cast<int>(steadyDots.values.size() / 3));
        }

        void updateArm() {
            Numbers reach;
            std::optional<Vector3> spot;
            if (game_) {
                const auto& round = game_->roundAt(time_);
                const double t = time_ - round.from;
                const Vec2 base = motion::shoulder(size_);
                const auto inScene = [&](const Vec2& p, double height) { return onTable({p[0] + base[0], p[1] + base[1]}, height); };
                const Vec2 angles = round.anglesAt(t);
                room_.poseArm(vector(inScene({0, 0}, motion::armHeight)), vector(inScene(motion::elbowAt(angles), motion::armHeight)),
                              vector(inScene(motion::hand(angles), motion::armHeight)));
                if (t >= std::min(round.decided, round.startMoving)) {
                    std::vector<Vec3> plan;
                    for (const auto& a : round.plan) plan.push_back(inScene(motion::hand(a), 0.006));
                    reach.curve(plan);
                    spot = vector(onTable(round.target, 0.004));
                }
            }
            room_.setLine(Room::Reach, reach.values.data(), reach.segments());
            room_.markSpot(spot, static_cast<float>(size_.puckRadius * 1.15));
        }

        // --- Drawing ---

        [[nodiscard]] int outsideWidth() const { return static_cast<int>(static_cast<float>(canvas_.size().width()) * outsideShare); }

        void draw() {
            const auto window = canvas_.size();
            const int width = window.width(), height = window.height(), left = outsideWidth();
            if (left < 10 || height < 10) return;// minimised
            const auto [position, along] = puckAt(time_);
            const Vec3 point = onTable(position), velocity{along[0], along[1], 0};
            const double r = motion::norm(point);
            const Vec3 seeming = motion::illusoryAcceleration(point, velocity);

            room_.movePuck(vector(point));
            const Numbers gaze{{0, 0, 0, static_cast<float>(point[0]), static_cast<float>(point[1]), static_cast<float>(point[2])}};
            room_.setLine(Room::Gaze, gaze.values.data(), 1);
            updateFan(point);
            updatePaths(point, velocity);
            updateArm();
            // The arrow's length is the perceived size of the seeming acceleration, scaled to fit.
            room_.setArrow(Room::Seeming, !game_ && arrow_ && motion::norm(seeming) > 0 ? std::optional(vector(motion::scale(seeming, 0.13 / r))) : std::nullopt);

            aim(left, height);
            const float thickness = canvas_.contentScale();
            room_.draw(Room::Outside, left, height, thickness);
            room_.aim(Room::Eye, {0, 0, 0}, vector(point));
            room_.draw(Room::Eye, width - left, height, thickness, left);

            updateLabels(r, along != Vec2{0, 0}, left, height, vector(motion::scale(point, 0.5)));
            renderer_.autoClear = false;
            renderer_.setViewport(0, 0, left, height);
            renderer_.setScissor(0, 0, left, height);
            renderer_.render(*leftLabels_, *camera_);
            renderer_.setViewport(left, 0, width - left, height);
            renderer_.setScissor(left, 0, width - left, height);
            renderer_.render(*rightLabels_, *camera_);
            renderer_.autoClear = true;
        }

        void aim(int width, int height) {
            const auto& [scale, curves, azimuth, elevation, zoom] = setup();
            const auto s = static_cast<float>(scale);
            const Vector3 middle = hitting_ ? Vector3(0.05f, 0.62f * s, -0.3f) : Vector3(0, 0.75f * s, -0.35f);
            const float narrow = std::max(1.f, 1.25f * static_cast<float>(height) / static_cast<float>(width));
            const float distance = (hitting_ ? 1.5f + 2.7f * s : 3.1f + 2.6f * s) * narrow / zoom;
            const float a = math::degToRad(azimuth), e = math::degToRad(elevation);
            room_.aim(Room::Outside, middle + Vector3(std::cos(e) * std::cos(a), std::cos(e) * std::sin(a), std::sin(e)) * distance, middle);
        }

        // --- Text ---

        void writeLabels() {
            using Place = TextOverlay::Place;
            const Color soft(0xc9d2dc);
            leftText_ = TextOverlay::create();
            leftLabels_->add(leftText_);
            const auto heading = leftText_->addText("The real scene", Place::TopLeft, 20);
            status_ = leftText_->addText(" ", Place::TopLeft, 15, soft);
            verdict_ = leftText_->addText(" ", Place::TopLeft, 18, 0xffc83d);
            for (auto& line : help_) line = leftText_->addText(" ", Place::BottomLeft, 14, soft);
            distance_ = leftText_->addText(" ", Place::TopRight, 16);
            distance_->screenAnchor.set(0, 0);
            distance_->center.set(0, 1);
            leftLabels_->add(distance_);// out of the overlay, to be placed beside the line of sight

            const auto rightText = TextOverlay::create();
            rightLabels_->add(rightText);
            const auto title = rightText->addText("Through the observer's eyes", Place::TopLeft, 20);
            seen_ = rightText->addText(" ", Place::TopLeft, 15, soft);

            shades_[0] = {shade(*leftLabels_), {heading, status_, verdict_}};
            shades_[1] = {shade(*leftLabels_), {help_.begin(), help_.end()}};
            shades_[2] = {shade(*rightLabels_), {title, seen_}};
        }

        /// A dark, see-through rectangle that makes the text on it easy to read.
        static std::shared_ptr<Sprite> shade(Scene& labels) {
            auto material = SpriteMaterial::create();
            material->color = Color(0x10141a);
            material->transparent = true;
            material->opacity = 0.55f;
            auto sprite = Sprite::create(material);
            sprite->screenSpace = true;
            sprite->renderOrder = -1;
            labels.add(sprite);
            return sprite;
        }

        /// Makes each shade as large as the text on it.
        void fitShades() {
            for (const auto& [sprite, texts] : shades_) {
                float width = 0, height = 0;
                for (const auto& line : texts) {
                    if (!line->visible) continue;
                    width = std::max(width, line->scale.x);
                    height += line->scale.y;
                }
                sprite->visible = height > 0;
                const float edge = std::round(12 * canvas_.contentScale());// as wide as the overlay's margin
                const bool top = sprite != shades_[1].first;
                sprite->center.set(0, top ? 1.f : 0.f);
                sprite->screenAnchor.set(0, top ? 1.f : 0.f);
                sprite->scale.set(width + 2 * edge, height + 2 * edge, 1);
            }
        }

        /// New text costs a new picture of it, so only when it changes.
        static void write(TextSprite& label, const std::string& words) {
            if (label.getText() != words) label.setText(words);
        }

        void updateLabels(double r, bool moving, int width, int height, const Vector3& halfway) {
            const std::string speed = slowness[slow_] == 1 ? "real time" : text("%d times slower", slowness[slow_]);
            write(*status_, text("%s, table %.1f m, %s", hitting_ ? "Hit the puck" : "Watch the puck", 2 * size_.halfLength, playing_ ? speed.c_str() : "paused"));
            write(*seen_, text(moving ? "%.2f times the size and speed at 1.5 m" : "%.2f times the size at 1.5 m", 1.5 / r));
            verdict_->visible = hitting_;
            if (hitting_) write(*verdict_, verdict());
            showHelp();

            fitShades();

            write(*distance_, text("%.2f m", r));
            const auto place = room_.onScreen(halfway);
            distance_->position.set(std::round((place.x + 1) / 2 * static_cast<float>(width) + 8), std::round((place.y + 1) / 2 * static_cast<float>(height) + 24), 0);
        }

        [[nodiscard]] std::string verdict() const {
            const auto& round = game_->roundAt(time_);
            const double t = time_ - round.from;
            const double late = round.expected - round.hitTime;
            if (late < 0.01 && round.struck && t >= *round.struck) return round.goal && t >= *round.stopped ? "Goal!" : "Hit.";
            if (late > 0.01 && t >= round.hitTime) return text("Missed: the hand comes %.2f s too late.", late);
            if (t >= round.startMoving) return "Moving to the predicted place.";
            if (t >= round.decided) return "Waiting, because the puck still looks slow.";
            return "Watching the puck.";
        }

        void showHelp() {
            const auto yes = [](bool on) { return on ? "on" : "off"; };
            const char* curves = setup().curves == Curves::None ? "none" : setup().curves == Curves::Figure6 ? "Figure 6" : "Figure 7";
            const char* path = path_ == motion::Path::Bank ? "bank shots" : path_ == motion::Path::Towards ? "towards and away" : "from side to side";
            const std::array<std::string, 7> lines{
                    "Red: where the puck will go. Yellow: how it would have to move to look steady.",
                    "1  Watch the puck    2  Hit the puck    Space  Pause    Comma, Full stop  Slower, faster",
                    text("T  Larger table    C  Light curves: %s    Y  Paths ahead: %s", curves, yes(paths_)),
                    hitting_ ? text("E  The player expects the puck to %s", expects_ == motion::Expects::Real ? "move as it really does" : "go on as it looks right now")
                             : text("P  Puck: %s    A  Green arrow, seeming acceleration: %s", path, yes(arrow_)),
                    hitting_ ? "Left, Right  Step in time"
                             : text("Up, Down  Eyes %.0f cm above the table    Left, Right  Step in time", 100 * eyeHeight_),
                    hitting_ ? "Mouse: drag to turn, wheel to zoom" : "Mouse: drag the puck to move it, drag beside it to turn, wheel to zoom",
                    "F  Full screen    H  Hide this help    Esc  Quit"};
            for (std::size_t i = 0; i < help_.size(); i++) {
                help_[i]->visible = showHelp_;
                if (showHelp_) write(*help_[i], lines[i]);
            }
        }

        // --- Keys and mouse ---

        void listen() {
            canvas_.onWindowResize([this](WindowSize size) {
                renderer_.setSize(size);
                stale_ = true;
            });
            canvas_.onKeyPressed([this](KeyEvent event) { press(event.key, false); });
            canvas_.onKeyRepeat([this](KeyEvent event) { press(event.key, true); });
            canvas_.onMouseDown([this](int button, Vector2 at) {
                if (button != 0 || at.x >= static_cast<float>(outsideWidth())) return;
                mouse_ = at;
                if (nearPuck(at)) {
                    if (const auto p = underMouse(at)) {
                        const auto position = puckAt(time_).position;
                        offset_ = Vec2{position[0] - (*p)[0], position[1] - (*p)[1]};
                        hold(position);
                        return;
                    }
                }
                turning_ = true;
            });
            canvas_.onMouseUp([this](int, Vector2) {
                turning_ = false;
                offset_.reset();
            });
            canvas_.onMouseMove([this](Vector2 at) {
                using Shape = PeripheralsEventSource::CursorShape;
                if (offset_) {
                    if (const auto p = underMouse(at)) hold({(*p)[0] + (*offset_)[0], (*p)[1] + (*offset_)[1]});
                } else if (turning_) {
                    stale_ = true;
                    setup().azimuth -= 0.4f * static_cast<float>(at.x - mouse_.x);
                    setup().elevation = std::clamp(setup().elevation + 0.4f * static_cast<float>(at.y - mouse_.y), 4.f, 89.f);
                } else {
                    canvas_.setCursorShape(nearPuck(at) ? Shape::Move : Shape::Arrow);
                }
                mouse_ = at;
            });
            canvas_.onMouseWheel([this](Vector2 delta) {
                stale_ = true;
                setup().zoom = std::clamp(setup().zoom * std::pow(1.1f, static_cast<float>(delta.y)), 0.5f, 4.f);
            });
        }

        /// A place in the left view, from -1 to 1 rightwards and upwards.
        [[nodiscard]] Vector2 inView(const Vector2& at) const {
            return {2 * at.x / static_cast<float>(outsideWidth()) - 1, 1 - 2 * at.y / static_cast<float>(canvas_.size().height())};
        }

        [[nodiscard]] bool nearPuck(const Vector2& at) const {
            if (hitting_) return false;
            const auto puck = room_.onScreen(vector(onTable(puckAt(time_).position))), mouse = inView(at);
            const float x = (puck.x - mouse.x) * static_cast<float>(outsideWidth()) / 2;
            const float y = (puck.y - mouse.y) * static_cast<float>(canvas_.size().height()) / 2;
            return std::hypot(x, y) < 26 * canvas_.contentScale();
        }

        [[nodiscard]] std::optional<Vec2> underMouse(const Vector2& at) const {
            const auto hit = room_.onTable(inView(at));
            if (!hit) return std::nullopt;
            return Vec2{hit->x - centre()[0], hit->y - centre()[1]};
        }

        void hold(const Vec2& at) {
            const double x = size_.halfWidth - size_.puckRadius, y = size_.halfLength - size_.puckRadius;
            playing_ = false;
            stale_ = true;
            held_ = Vec2{std::clamp(at[0], -x, x), std::clamp(at[1], -y, y)};
        }

        void step(double seconds) {
            playing_ = false;
            held_.reset();
            time_ = std::fmod(time_ + seconds + period(), period());
        }

        void press(Key key, bool repeated) {
            stale_ = true;
            switch (key) {// these go on while the key is held down
                case Key::LEFT: return step(-0.02);
                case Key::RIGHT: return step(0.02);
                case Key::UP:
                case Key::DOWN:
                    if (hitting_) return;
                    eyeHeight_ = std::clamp(eyeHeight_ + (key == Key::UP ? 0.05 : -0.05), 0., 0.9);
                    return arrange();
                default: break;
            }
            if (repeated) return;
            switch (key) {
                case Key::NUM_1: return choose(false);
                case Key::NUM_2: return choose(true);
                case Key::SPACE:
                    playing_ = !playing_;
                    if (playing_) held_.reset();
                    last_ = std::chrono::steady_clock::now();
                    return;
                case Key::COMMA: slow_ = std::min(slow_ + 1, static_cast<int>(slowness.size()) - 1); return;
                case Key::PERIOD: slow_ = std::max(slow_ - 1, 0); return;
                case Key::T:
                    setup().tableScale = setup().tableScale == 3 ? 1 : setup().tableScale + 1;
                    return arrange();
                case Key::C: setup().curves = static_cast<Curves>((static_cast<int>(setup().curves) + 1) % 3); return;
                case Key::Y: paths_ = !paths_; return;
                case Key::A: arrow_ = !arrow_; return;
                case Key::P:
                    if (hitting_) return;
                    path_ = static_cast<motion::Path>((static_cast<int>(path_) + 1) % 3);
                    time_ = 0;
                    held_.reset();
                    return;
                case Key::E:
                    if (!hitting_) return;
                    expects_ = expects_ == motion::Expects::Real ? motion::Expects::Looks : motion::Expects::Real;
                    return arrange();
                case Key::H: showHelp_ = !showHelp_; return;
                case Key::F: canvas_.setFullscreen(!canvas_.isFullscreen()); return;
                default: return;
            }
        }

        Canvas& canvas_;
        GLRenderer renderer_;
        Room room_;

        // The arm is life-size, so its table is too.
        Setup watch_{2, Curves::Figure6, -32, 24}, hit_{1, Curves::None, -50, 38};
        bool hitting_ = false;
        motion::Table size_{};
        std::optional<motion::Game> game_;
        motion::Path path_ = motion::Path::Bank;
        motion::Expects expects_ = motion::Expects::Real;
        double eyeHeight_ = 0.8, time_ = 0;
        int slow_ = 2;
        bool playing_ = true, paths_ = true, arrow_ = true, showHelp_ = true;
        std::optional<Vec2> held_;  // where the mouse has put the puck
        std::optional<Vec2> offset_;// from the mouse to the puck, while it is dragged
        bool turning_ = false;
        bool stale_ = true;// something has changed since the last frame
        Vector2 mouse_;
        std::chrono::steady_clock::time_point last_ = std::chrono::steady_clock::now();

        std::shared_ptr<Scene> leftLabels_ = Scene::create(), rightLabels_ = Scene::create();
        std::shared_ptr<PerspectiveCamera> camera_ = PerspectiveCamera::create();
        std::shared_ptr<TextOverlay> leftText_;
        std::shared_ptr<TextSprite> status_, verdict_, distance_, seen_;
        std::array<std::shared_ptr<TextSprite>, 7> help_;
        std::array<std::pair<std::shared_ptr<Sprite>, std::vector<std::shared_ptr<TextSprite>>>, 3> shades_;
    };

    int failed(const std::string& reason) {
        const std::string message = "The air hockey scene could not start. It needs OpenGL 3.3.\n" + reason;
#ifdef _WIN32
        MessageBoxA(nullptr, message.c_str(), "Air hockey as we see it", MB_ICONERROR);
#else
        std::cerr << message << std::endl;
#endif
        return 1;
    }

}// namespace

int main() {
    try {
        Canvas canvas(Canvas::Parameters().title("Air hockey as we see it").size(1280, 680).antialiasing(4));
        Program program(canvas);
        program.run();
        return 0;
    } catch (const std::exception& error) {
        return failed(error.what());
    }
}
