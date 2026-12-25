// The air hockey scene as a program with its own window: the room on the left,
// and what the observer sees on the right. It does the same as the first two
// pictures of docs/air-hockey, whose page.js has the same steps.
#include "ball.hpp"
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

    /// Watching the puck, hitting it, watching a ball, or catching it.
    enum class Mode { Watch,
                      Hit,
                      Ball,
                      Catch };

    /// What one setup remembers while another one is shown.
    struct Setup {
        double tableScale;
        Curves curves;
        float azimuth, elevation;
        float zoom = 1;
    };

    struct NamedThrow {
        motion::Throw name;
        const char* words;
    };
    constexpr std::array<NamedThrow, 6> watchThrows{{{motion::Throw::Lob, "high, to the hand"}, {motion::Throw::Fast, "fast, to the hand"}, {motion::Throw::Eyes, "at 45 degrees, towards the eyes"}, {motion::Throw::Short, "at 45 degrees, lands too short"}, {motion::Throw::Long, "at 45 degrees, flies too far"}, {motion::Throw::Past, "past the head"}}};
    constexpr std::array<NamedThrow, 5> catchThrows{{{motion::Throw::High, "high, over the shoulder"}, {motion::Throw::Chest, "fast, at the chest"}, {motion::Throw::Eyes, "at the eyes"}, {motion::Throw::Wide, "to the right"}, {motion::Throw::Low, "low, to the left"}}};
    constexpr std::array<double, 3> distances{motion::nearby, 15, 30};// from the machine, when watching
    // Errors across the line of sight and along it, as shares of the distance
    constexpr std::array<std::array<double, 2>, 5> sightErrors{{{0, 0}, {0.005, 0.02}, {0.007, 0.03}, {0.01, 0.04}, {0.01, 0.01}}};

    class Program {
    public:
        explicit Program(Canvas& canvas)
            : canvas_(canvas), renderer_(canvas), room_(renderer_, floorboards(1024), playingField(1024)) {
            writeLabels();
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

        // --- The four setups: how the puck and the ball move ---

        Setup& setup() { return setups_[static_cast<std::size_t>(mode_)]; }
        [[nodiscard]] bool throwing() const { return mode_ == Mode::Ball || mode_ == Mode::Catch; }
        [[nodiscard]] motion::Throw thrown() const { return mode_ == Mode::Catch ? catchThrows[catchThrow_].name : watchThrows[watchThrow_].name; }
        [[nodiscard]] double distance() const { return mode_ == Mode::Ball ? distances[from_] : motion::nearby; }
        /// How much larger the scene is for a long throw.
        [[nodiscard]] double enlarged() const { return distance() / motion::nearby; }
        [[nodiscard]] double ballRadius() const { return football_ ? 0.11 : 0.0335; }
        [[nodiscard]] double period() const {
            if (catching_) return catching_->duration + 0.2;
            if (mode_ == Mode::Ball) return motion::flightTime(thrown(), distance()) + 0.5;
            return game_ ? game_->duration : motion::period(path_, size_);
        }
        /// When the ball's flight ends.
        [[nodiscard]] double flightEnd() const { return catching_ ? catching_->end : motion::flightTime(thrown(), distance()); }
        [[nodiscard]] motion::Ball ballAt(double t) const { return catching_ ? catching_->ball(t) : motion::ball(thrown(), t, distance()); }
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
            catching_.reset();
            if (mode_ == Mode::Hit) game_.emplace(size_, expects_);
            if (mode_ == Mode::Catch) catching_.emplace(motion::Attempt{thrown(), foresees_, corrects_, ballRadius(), sightErrors[sight_][0], sightErrors[sight_][1], seed_});
            time_ = std::fmod(time_, period());
            held_.reset();
            const ArmSize arm{static_cast<float>(motion::upperArm), static_cast<float>(motion::forearm), static_cast<float>(motion::armHeight)};
            if (throwing()) {
                // The floor between the observer and the machine, in the form of a table.
                const double eyes = motion::ballEyeHeight - 0.8;
                room_.arrange(static_cast<float>(eyes), {2, 1.5f, 3, 0.8f}, {0, 2.6f, static_cast<float>(-eyes)}, mode_ == Mode::Catch ? Room::Catching : Room::Throwing, arm);
                room_.placeMachine(vector(motion::mouth(distance())), vector(motion::launch(thrown(), distance())), static_cast<float>(ballRadius()));
                return;
            }
            const double eyes = game_ ? motion::playerEyeHeight : eyeHeight_;
            room_.arrange(static_cast<float>(eyes),
                          {static_cast<float>(size_.scale), static_cast<float>(size_.halfWidth), static_cast<float>(size_.halfLength), static_cast<float>(size_.height)},
                          vector(centre()), game_ ? Room::Playing : Room::Watching, arm);
        }

        void choose(Mode mode) {
            if (mode == mode_) return;
            mode_ = mode;
            restart();
        }

        /// From the beginning, after a change of what happens.
        void restart() {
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
                    for (double t = dotStep * enlarged(); t <= duration; t += dotStep * enlarged()) {
                        dots.add(motion::geodesic(point, velocities[i], t));
                        dots.values.push_back(static_cast<float>(i));
                    }
                }
            }
            room_.setLine(Room::Thin, thin.values.data(), thin.segments());
            room_.setLine(Room::Thick, thick.values.data(), thick.segments());
            room_.setFanDots(dots.values.data(), static_cast<int>(dots.values.size() / 4));
        }

        /// The ball's real path ahead. The other one would look straight and steady, or,
        /// for the player who catches, it is where the player expects the ball to go.
        void ballPaths(Numbers& real, Numbers& steady, Numbers& realDots, Numbers& steadyDots) const {
            const double left = flightEnd() - time_;
            const auto [point, velocity] = ballAt(time_);
            const auto* plan = catching_ ? catching_->planAt(time_) : nullptr;
            const double until = catching_ ? (plan ? plan->from + plan->time - time_ : 0) : left;
            const auto other = [&](double t) { return catching_ ? catching_->belief(*plan, time_ + t) : motion::geodesic(point, velocity, t); };
            std::vector<Vec3> course, curve;
            for (int i = 0; i <= 40; i++) {
                course.push_back(ballAt(time_ + left * i / 40).position);
                if (until > 0) curve.push_back(other(until * i / 40));
            }
            real.curve(course);
            steady.curve(curve);
            for (double t = 0.05; t <= left; t += 0.05) realDots.add(ballAt(time_ + t).position);
            for (double t = 0.05; t <= until; t += 0.05) steadyDots.add(other(t));
        }

        /// The puck's real path ahead, and the one that would look straight and steady.
        void updatePaths(const Vec3& point, const Vec3& velocity) {
            Numbers real, steady, realDots, steadyDots;
            if (throwing()) {
                if (paths_ && time_ < flightEnd()) ballPaths(real, steady, realDots, steadyDots);
            } else if (paths_ && motion::norm(velocity) > 1e-9) {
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
            if (catching_) return updateCatcher();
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

        /// The arm that catches, and where the hand and the ball are expected to meet.
        void updateCatcher() {
            const auto inScene = [](const Vec3& p) { return motion::add(p, motion::shoulderPlace); };
            const auto [elbow, hand] = motion::joints(catching_->arm(time_));
            const double closed = catching_->caught ? std::clamp((time_ - *catching_->caught) / 0.08, 0., 1.) : 0;
            room_.poseCatch(vector(motion::shoulderPlace), vector(inScene(elbow)), vector(inScene(hand)), vector(catching_->palm(time_)),
                            static_cast<float>(closed * (football_ ? 0.35 : 1)));
            Numbers reach;
            std::optional<Vector3> spot;
            Vec3 facing{0, 0, 1};
            if (const auto* plan = catching_->planAt(time_)) {
                std::vector<Vec3> way;
                for (int i = 0; i <= 32; i++) way.push_back(inScene(motion::joints(motion::along(*plan, plan->time * i / 32)).hand));
                reach.curve(way);
                spot = vector(plan->ball.position);
                facing = motion::scale(plan->ball.velocity, 1 / motion::norm(plan->ball.velocity));
            }
            room_.setLine(Room::Reach, reach.values.data(), reach.segments());
            room_.markSpot(spot, static_cast<float>(std::max(0.05, 1.3 * ballRadius())), vector(facing));
        }

        /// The accelerations. With the puck, the arrow's length is the perceived size of the
        /// seeming one, scaled to fit. The ball's are 6 cm for each m/s^2, but at most 1.5 m, and larger for long throws.
        void updateArrows(const Vec3& point, const Vec3& velocity) {
            const Vec3 pull{0, 0, throwing() ? -motion::gravity : 0};
            const Vec3 seeming = motion::seemingAcceleration(point, velocity, pull);
            const bool shown = arrow_ && !game_ && !catching_ && motion::norm(velocity) > 0;
            const auto arrow = [&](const Vec3& a) {
                return std::optional(vector(motion::scale(a, throwing() ? enlarged() * std::min(0.06, 1.5 / motion::norm(a)) : 0.13 / motion::norm(point))));
            };
            room_.setArrow(Room::Seeming, shown && motion::norm(seeming) > 0.05 ? arrow(seeming) : std::nullopt);
            room_.setArrow(Room::Gravity, shown && throwing() ? arrow(pull) : std::nullopt);
        }

        // --- Drawing ---

        [[nodiscard]] int outsideWidth() const { return static_cast<int>(static_cast<float>(canvas_.size().width()) * outsideShare); }

        /// The puck or the ball, from the eyes.
        [[nodiscard]] motion::Ball nowSeen() const {
            if (throwing()) return ballAt(time_);
            const auto [position, along] = puckAt(time_);
            return {onTable(position), {along[0], along[1], 0}};
        }

        void draw() {
            const auto window = canvas_.size();
            const int width = window.width(), height = window.height(), left = outsideWidth();
            if (left < 10 || height < 10) return;// minimised
            const auto [point, velocity] = nowSeen();
            const double r = motion::norm(point);

            room_.movePuck(vector(point));
            const Numbers gaze{{0, 0, 0, static_cast<float>(point[0]), static_cast<float>(point[1]), static_cast<float>(point[2])}};
            room_.setLine(Room::Gaze, gaze.values.data(), 1);
            updateFan(point);
            updatePaths(point, velocity);
            updateArm();
            updateArrows(point, velocity);

            aim(left, height);
            const float thickness = canvas_.contentScale();
            room_.draw(Room::Outside, left, height, thickness);
            room_.aim(Room::Eye, {0, 0, 0}, vector(point));
            room_.draw(Room::Eye, width - left, height, thickness, left);

            updateLabels(r, velocity != Vec3{0, 0, 0}, left, height, vector(motion::scale(point, 0.5)));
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
            const auto s = static_cast<float>(scale), large = static_cast<float>(enlarged());
            const Vector3 middle = std::array{Vector3(0, 0.75f * s, -0.35f), Vector3(0.05f, 0.62f * s, -0.3f), Vector3(0, 2.8f * large, 0.75f * large - 0.9f), Vector3(0.05f, 0.6f, -0.45f)}[static_cast<std::size_t>(mode_)];
            const float away = std::array{3.1f + 2.6f * s, 1.5f + 2.7f * s, 10.5f * large, 4.9f}[static_cast<std::size_t>(mode_)];
            const float narrow = std::max(1.f, 1.25f * static_cast<float>(height) / static_cast<float>(width));
            const float distance = away * narrow / zoom;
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
            const char* name = std::array{"Air hockey, watch the puck", "Air hockey, hit the puck", "Thrown ball, watch it", "Thrown ball, catch it"}[static_cast<std::size_t>(mode_)];
            const char* pace = playing_ ? speed.c_str() : "paused";
            write(*status_, mode_ == Mode::Ball ? text("%s from %.0f m, %s", name, distance(), pace) : throwing() ? text("%s, %s", name, pace) : text("%s, table %.1f m, %s", name, 2 * size_.halfLength, pace));
            write(*seen_, text(moving ? "%.2f times the size and speed at 1.5 m" : "%.2f times the size at 1.5 m", 1.5 / r));
            verdict_->visible = game_ || catching_;
            if (verdict_->visible) write(*verdict_, catching_ ? catchVerdict() : verdict());
            showHelp();

            fitShades();

            distance_->visible = !catching_ || time_ < catching_->end;
            write(*distance_, text("%.2f m", r));
            const auto place = room_.onScreen(halfway);
            distance_->position.set(std::round((place.x + 1) / 2 * static_cast<float>(width) + 8), std::round((place.y + 1) / 2 * static_cast<float>(height) + 24), 0);
        }

        [[nodiscard]] std::string catchVerdict() const {
            if (time_ > catching_->end) {
                if (catching_->caught) return "Caught!";
                return text("Missed. The hand was %.0f cm from the right place when it was nearest.", std::max(1., std::round(100 * catching_->closest)));
            }
            return catching_->planAt(time_) ? "The hand moves to where the player expects the ball." : "The player watches the ball.";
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
            const std::string light = text("C  Light curves: %s    Y  Paths ahead: %s", curves, yes(paths_));
            const std::string ball = text("B  Throw: %s    O  Ball: %s", mode_ == Mode::Catch ? catchThrows[catchThrow_].words : watchThrows[watchThrow_].words, football_ ? "football" : "tennis ball");
            const std::string turn = "Left, Right  Step in time    Mouse: drag to turn, wheel to zoom";
            const std::string yellow = catching_ ? "where the player expects it to go." : "how it would have to move to look steady.";

            std::vector<std::string> lines{
                    text("Red: where the %s will go. Yellow: ", throwing() ? "ball" : "puck") + yellow,
                    "Air hockey:  1  Watch  2  Hit    Thrown ball:  3  Watch  4  Catch",
                    "Space  Pause    Comma, Full stop  Slower, faster",
            };
            if (throwing()) {
                lines.push_back(light);
                lines.push_back(ball);
            } else {
                lines.push_back("T  Larger table    " + light);
            }
            switch (mode_) {
                case Mode::Watch:
                    lines.push_back(text("P  Puck: %s    A  Green arrow, seeming acceleration: %s", path, yes(arrow_)));
                    lines.push_back(text("Up, Down  Eyes %.0f cm above the table    Left, Right  Step in time", 100 * eyeHeight_));
                    lines.emplace_back("Mouse: drag the puck to move it, drag beside it to turn, wheel to zoom");
                    break;
                case Mode::Hit:
                    lines.push_back(text("E  The player expects the puck to %s", expects_ == motion::Expects::Real ? "move as it really does" : "go on as it looks right now"));
                    lines.push_back(turn);
                    break;
                case Mode::Ball:
                    lines.push_back(text("D  Thrown from %.0f m    A  Arrows, blue for gravity and green for the seeming acceleration: %s", distance(), yes(arrow_)));
                    lines.push_back(turn);
                    break;
                case Mode::Catch:
                    lines.push_back(text("E  The player expects the ball to %s", std::array{"fall as it really does", "fly straight on, without gravity", "move steadily, as it looks right now"}[static_cast<std::size_t>(foresees_)]));
                    lines.push_back(text("S  Error in direction %.1f %%, in distance %.0f %%    K  Corrections every 0.1 s: %s    R  Throw again", 100 * sightErrors[sight_][0], 100 * sightErrors[sight_][1], yes(corrects_)));
                    lines.push_back(turn);
                    break;
            }
            lines.emplace_back("F  Full screen    H  Hide this help    Esc  Quit");
            for (std::size_t i = 0; i < help_.size(); i++) {
                help_[i]->visible = showHelp_ && i < lines.size();
                if (help_[i]->visible) write(*help_[i], lines[i]);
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
            if (mode_ != Mode::Watch) return false;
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
                    if (mode_ != Mode::Watch) return;
                    eyeHeight_ = std::clamp(eyeHeight_ + (key == Key::UP ? 0.05 : -0.05), 0., 0.9);
                    return arrange();
                default: break;
            }
            if (repeated) return;
            switch (key) {
                case Key::NUM_1: return choose(Mode::Watch);
                case Key::NUM_2: return choose(Mode::Hit);
                case Key::NUM_3: return choose(Mode::Ball);
                case Key::NUM_4: return choose(Mode::Catch);
                case Key::SPACE:
                    playing_ = !playing_;
                    if (playing_) held_.reset();
                    last_ = std::chrono::steady_clock::now();
                    return;
                case Key::COMMA: slow_ = std::min(slow_ + 1, static_cast<int>(slowness.size()) - 1); return;
                case Key::PERIOD: slow_ = std::max(slow_ - 1, 0); return;
                case Key::T:
                    if (throwing()) return;
                    setup().tableScale = setup().tableScale == 3 ? 1 : setup().tableScale + 1;
                    return arrange();
                case Key::C: setup().curves = static_cast<Curves>((static_cast<int>(setup().curves) + 1) % 3); return;
                case Key::Y: paths_ = !paths_; return;
                case Key::A: arrow_ = !arrow_; return;
                case Key::P:
                    if (mode_ != Mode::Watch) return;
                    path_ = static_cast<motion::Path>((static_cast<int>(path_) + 1) % 3);
                    time_ = 0;
                    held_.reset();
                    return;
                case Key::B:
                    if (mode_ == Mode::Ball) watchThrow_ = (watchThrow_ + 1) % watchThrows.size();
                    if (mode_ == Mode::Catch) catchThrow_ = (catchThrow_ + 1) % catchThrows.size();
                    return throwing() ? restart() : void();
                case Key::D:
                    if (mode_ != Mode::Ball) return;
                    from_ = (from_ + 1) % distances.size();
                    return restart();
                case Key::O:
                    football_ = throwing() ? !football_ : football_;
                    return throwing() ? restart() : void();
                case Key::S:
                case Key::K:
                case Key::R:
                    if (mode_ != Mode::Catch) return;
                    if (key == Key::S) sight_ = (sight_ + 1) % sightErrors.size();
                    if (key == Key::K) corrects_ = !corrects_;
                    if (key == Key::R) seed_++;
                    return restart();
                case Key::E:
                    if (mode_ == Mode::Catch) {
                        foresees_ = static_cast<motion::Foresees>((static_cast<int>(foresees_) + 1) % 3);
                        return restart();
                    }
                    if (mode_ != Mode::Hit) return;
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

        // In the order of Mode. The arm is life-size, so its table is too.
        std::array<Setup, 4> setups_{{{2, Curves::Figure7, -32, 24}, {1, Curves::None, -50, 38}, {2, Curves::Figure7, -28, 12}, {2, Curves::None, -8, 14}}};
        Mode mode_ = Mode::Watch;
        motion::Table size_{};
        std::optional<motion::Game> game_;
        motion::Path path_ = motion::Path::Bank;
        motion::Expects expects_ = motion::Expects::Real;
        std::optional<motion::Catch> catching_;
        motion::Foresees foresees_ = motion::Foresees::Real;
        std::size_t watchThrow_ = 0, catchThrow_ = 0, from_ = 0, sight_ = 2;// places in the lists above
        bool football_ = false, corrects_ = true;
        int seed_ = 1;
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
        std::array<std::shared_ptr<TextSprite>, 9> help_;
        std::array<std::pair<std::shared_ptr<Sprite>, std::vector<std::shared_ptr<TextSprite>>>, 3> shades_;
    };

    int failed(const std::string& reason) {
        const std::string message = "The program could not start. It needs OpenGL 3.3.\n" + reason;
#ifdef _WIN32
        MessageBoxA(nullptr, message.c_str(), "Moving objects as we see them", MB_ICONERROR);
#else
        std::cerr << message << std::endl;
#endif
        return 1;
    }

}// namespace

int main() {
    try {
        Canvas canvas(Canvas::Parameters().title("Moving objects as we see them").size(1280, 680).antialiasing(4));
        Program program(canvas);
        program.run();
        return 0;
    } catch (const std::exception& error) {
        return failed(error.what());
    }
}
