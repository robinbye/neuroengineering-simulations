// See docs/air-hockey/geometry.js and arm.js, where the same steps are explained
// in more detail.
#include "motion.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace motion {

    namespace {

        constexpr double pi = 3.14159265358979323846;

        double length(const Vec2& a) { return std::hypot(a[0], a[1]); }
        double dot(const Vec2& a, const Vec2& b) { return a[0] * b[0] + a[1] * b[1]; }
        Vec2 plus(const Vec2& a, const Vec2& b, double k = 1) { return {a[0] + k * b[0], a[1] + k * b[1]}; }
        double sign(double v) { return v < 0 ? -1 : 1; }

    }// namespace

    double dot(const Vec3& a, const Vec3& b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
    double norm(const Vec3& a) { return std::sqrt(dot(a, a)); }
    Vec3 add(const Vec3& a, const Vec3& b) { return {a[0] + b[0], a[1] + b[1], a[2] + b[2]}; }
    Vec3 scale(const Vec3& a, double k) { return {a[0] * k, a[1] * k, a[2] * k}; }

    // --- Perceived visual space ---

    std::vector<Vec3> fan(Plane plane, const Vec3& point) {
        Vec3 across{1, 0, 0}, up{0, 0, 1};
        if (plane == Plane::Normal) {
            const double theta = std::atan2(point[1], point[0]);
            const double phi = std::atan2(point[2], std::hypot(point[0], point[1]));
            across = {std::sin(theta), -std::cos(theta), 0};
            up = {-std::sin(phi) * std::cos(theta), -std::sin(phi) * std::sin(theta), std::cos(phi)};
        }
        std::vector<Vec3> velocities;
        for (int i = 0; i < 36; i++) {
            const double a = i * pi / 18;
            velocities.push_back(add(scale(across, std::cos(a)), scale(up, std::sin(a))));
        }
        return velocities;
    }

    Vec3 geodesic(const Vec3& point, const Vec3& velocity, double t) {
        // The logarithm of the distance changes at a constant rate, while the
        // direction moves along a great circle at a constant rate.
        const double r = norm(point);
        const Vec3 u = scale(point, 1 / r);
        const double growth = dot(u, velocity) / r;
        const Vec3 turn = add(scale(velocity, 1 / r), scale(u, -growth));
        const double rate = norm(turn);
        const Vec3 n = rate > 1e-14 ? scale(turn, 1 / rate) : Vec3{0, 0, 0};
        const double far = r * std::exp(growth * t);
        return add(scale(u, far * std::cos(rate * t)), scale(n, far * std::sin(rate * t)));
    }

    Vec3 illusoryAcceleration(const Vec3& point, const Vec3& velocity) {
        const Vec3 toward = scale(point, dot(velocity, velocity));
        const Vec3 along = scale(velocity, -2 * dot(point, velocity));
        return scale(add(toward, along), 1 / dot(point, point));
    }

    // --- The table and the puck ---

    namespace {

        constexpr double puckSpeed = 2;

        struct Route {
            Vec2 direction, half;
        };

        Route route(Path path, const Table& size) {
            const Vec2 half{size.halfWidth - size.puckRadius, size.halfLength - size.puckRadius};
            if (path == Path::Towards) return {{0, -1}, {half[0], 0.84 * size.scale}};
            if (path == Path::Across) return {{1, 0}, half};
            return {{half[0], -2 * half[1]}, half};
        }

        /// Position and sign of motion after travelling `d` back and forth from 0.
        Vec2 bounce(double d, double half) {
            const double s = std::fmod(std::fmod(d / half, 4) + 4, 4);
            if (s < 1) return {s * half, 1};
            if (s < 3) return {(2 - s) * half, -1};
            return {(s - 4) * half, 1};
        }

    }// namespace

    Table table(double scale) { return {scale, 0.525 * scale, 1.05 * scale, 0.8, 0.04 * scale}; }

    double period(Path path, const Table& size) {
        const auto [direction, half] = route(path, size);
        const double rate = puckSpeed / length(direction);
        const int i = direction[0] != 0 ? 0 : 1;
        return 4 * half[i] / (rate * std::abs(direction[i]));
    }

    Puck puck(Path path, double t, const Table& size) {
        const auto [direction, half] = route(path, size);
        const double rate = puckSpeed / length(direction);
        Puck now{};
        for (int i = 0; i < 2; i++) {
            const auto [at, way] = bounce(rate * std::abs(direction[i]) * t, half[i]);
            now.position[i] = direction[i] < 0 ? -at : at;
            now.velocity[i] = rate * direction[i] * way;
        }
        return now;
    }

    Vec3 tableCentre(double eyeHeight, const Table& size) {
        const double toEnd = std::sqrt(1.5 * 1.5 - eyeHeight * eyeHeight) - table(1).halfLength;
        return {0, toEnd + size.halfLength, -eyeHeight};
    }

    // --- The arm ---

    namespace {

        constexpr double L1 = upperArm, L2 = forearm, M1 = 2.52, M2 = 2.07, A1 = 0.142, A2 = 0.225;
        constexpr double I1 = 0.019 + M1 * A1 * A1 + M2 * L1 * L1;
        constexpr double I3 = 0.021 + M2 * A2 * A2;
        constexpr double I5 = M2 * L1 * A2;

        constexpr Vec2 restingHand{0, 0.33};
        constexpr double toTable = 0.2;// from the egocentre to the near end of the table
        constexpr double moveTime = 0.5, returnTime = 0.7;
        constexpr double serveSpeed = 2, shotSpeed = 3;
        constexpr double tick = 0.001;

        struct Motion {
            Vec2 angles, velocity;
        };

        /// Acceleration of the joints in free motion, without muscle force.
        Vec2 acceleration(const Motion& s) {
            const double c = std::cos(s.angles[1]);
            const double j11 = I1 + I3 + 2 * I5 * c, j12 = I3 + I5 * c, j22 = I3;
            const auto [v1, v2] = s.velocity;
            const double k = I5 * std::sin(s.angles[1]) / (j11 * j22 - j12 * j12);
            return {k * (j12 * v1 * v1 + 2 * j22 * v1 * v2 + j22 * v2 * v2),
                    -k * (j11 * v1 * v1 + 2 * j12 * v1 * v2 + j12 * v2 * v2)};
        }

        /// Free motion for `duration` (may be negative), in Runge-Kutta steps.
        std::vector<Motion> freeMotion(Motion s, double duration, int steps) {
            const double h = duration / steps;
            const auto rate = [](const Motion& m) { return Motion{m.velocity, acceleration(m)}; };
            const auto ahead = [](const Motion& m, const Motion& k, double f) {
                return Motion{plus(m.angles, k.angles, f), plus(m.velocity, k.velocity, f)};
            };
            std::vector<Motion> path{s};
            for (int i = 0; i < steps; i++) {
                const Motion k1 = rate(s), k2 = rate(ahead(s, k1, h / 2)), k3 = rate(ahead(s, k2, h / 2)), k4 = rate(ahead(s, k3, h));
                s = ahead(ahead(ahead(ahead(s, k1, h / 6), k2, h / 3), k3, h / 3), k4, h / 6);
                path.push_back(s);
            }
            return path;
        }

        std::vector<Vec2> anglesOf(const std::vector<Motion>& path) {
            std::vector<Vec2> angles;
            for (const auto& s : path) angles.push_back(s.angles);
            return angles;
        }

        Vec2 handVelocity(const Motion& s) {
            const auto [a, b] = s.angles;
            const auto [va, vb] = s.velocity;
            return {-L1 * std::sin(a) * va - L2 * std::sin(a + b) * (va + vb),
                    L1 * std::cos(a) * va + L2 * std::cos(a + b) * (va + vb)};
        }

        /// Joint angles that put the hand at a point, with the elbow to the right.
        Vec2 jointAngles(const Vec2& at) {
            const double d = length(at);
            if (d > L1 + L2 || d < std::abs(L1 - L2)) throw std::range_error("out of reach");
            return {std::atan2(at[1], at[0]) - std::acos((d * d + L1 * L1 - L2 * L2) / (2 * L1 * d)),
                    pi - std::acos((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2))};
        }

        /// Starting velocity of the geodesic from one posture to another in 1 s.
        Vec2 connect(const Vec2& from, const Vec2& to) {
            const auto miss = [&](const Vec2& v) { return plus(freeMotion({from, v}, 1, 40).back().angles, to, -1); };
            Vec2 v = plus(to, from, -1);
            for (int i = 0; i < 30; i++) {
                const Vec2 e = miss(v);
                if (length(e) < 1e-11) return v;
                const double d = 1e-6;
                const Vec2 p = plus(miss({v[0] + d, v[1]}), e, -1), q = plus(miss({v[0], v[1] + d}), e, -1);
                const double det = (p[0] * q[1] - q[0] * p[1]) / d;
                v = {v[0] - (q[1] * e[0] - q[0] * e[1]) / det, v[1] - (p[0] * e[1] - p[1] * e[0]) / det};
            }
            throw std::runtime_error("no geodesic found");
        }

        /// How far along its path the hand is, from 0 at rest to 1 at the hit.
        double timing(double t, double start, double speed) {
            const auto cubic = [](double x, double a, double b, double ma, double mb) {
                const double x2 = x * x, x3 = x2 * x;
                return a * (1 - 3 * x2 + 2 * x3) + b * (3 * x2 - 2 * x3) + ma * (x - 2 * x2 + x3) + mb * (x3 - x2);
            };
            const double out = (t - start) / moveTime;
            if (out <= 0) return 0;
            if (out <= 1) return cubic(out, 0, 1, 0, speed * moveTime);
            const double back = (out - 1) * moveTime / returnTime;
            return back >= 1 ? 0 : cubic(back, 1, 0, speed * returnTime, 0);
        }

        // Where the puck starts, which side it bounces off, and where it is hit.
        constexpr std::array<Serve, 4> serves{{{0.1, 0, 0.36}, {0.75, 1, 0.03}, {0.6, 0, 0.4}, {0.3, 0, 0.02}}};

    }// namespace

    Vec2 elbowAt(const Vec2& angles) { return {L1 * std::cos(angles[0]), L1 * std::sin(angles[0])}; }

    Vec2 hand(const Vec2& angles) {
        const double both = angles[0] + angles[1];
        return plus(elbowAt(angles), {L2 * std::cos(both), L2 * std::sin(both)});
    }

    Vec3 playerTableCentre(const Table& size) { return {0, toTable + size.halfLength, -playerEyeHeight}; }
    Vec2 shoulder(const Table& size) { return {0.21, -size.halfLength - toTable}; }

    Round::Round(const Serve& serve, const Table& size, Expects expects) {
        const double hx = size.halfWidth - size.puckRadius, hy = size.halfLength - size.puckRadius;
        const double goalHalf = 0.15 * size.scale;
        const double reach = size.puckRadius + 0.048 * size.scale;
        const Vec2 origin = shoulder(size);

        // The real course of the puck up to the hit
        const Vec2 start{serve.from * hx, hy};
        target = {serve.hitAt, origin[1] + 0.48 + reach};
        const double unfolded = serve.bank ? 2 * serve.bank * hx - target[0] : target[0];
        const Vec2 way{unfolded - start[0], target[1] - start[1]};
        const double distance = length(way);
        const Vec2 served{way[0] / distance * serveSpeed, way[1] / distance * serveSpeed};
        hitTime = distance / serveSpeed;
        const Vec2 incoming{serve.bank ? -served[0] : served[0], served[1]};

        // The shot, and the place and speed of the mallet that give it
        const Vec2 aim{-target[0], size.halfLength - target[1]};
        const Vec2 shot{aim[0] * shotSpeed / length(aim), aim[1] * shotSpeed / length(aim)};
        const Vec2 change = plus(shot, incoming, -1);
        const double push = length(change);
        const Vec2 normal{change[0] / push, change[1] / push};
        const double needed = (shotSpeed * shotSpeed - serveSpeed * serveSpeed) / (2 * push);
        const Vec2 contact = plus(plus(target, normal, -reach), origin, -1);

        // The hand's path: the geodesic from rest to the hit, with a little to spare
        const Vec2 rest = jointAngles(restingHand);
        const Vec2 velocity = connect(rest, jointAngles(contact));
        speed_ = needed / dot(handVelocity(freeMotion({rest, velocity}, 1, 40).back()), normal);
        before_ = anglesOf(freeMotion({rest, velocity}, -0.5, 50));
        after_ = anglesOf(freeMotion({rest, velocity}, 2, 200));
        plan.assign(after_.begin(), after_.begin() + 101);

        // When does the player expect the puck?
        decided = hitTime - moveTime;
        expected = hitTime;
        if (expects == Expects::Looks) {
            const Vec3 eye = playerTableCentre(size);
            const Vec2 current = plus(target, incoming, -moveTime);
            const Vec3 now = add(eye, {current[0], current[1], 0}), then = add(eye, {target[0], target[1], 0});
            const double r = norm(now);
            const double radial = motion::dot(now, {incoming[0], incoming[1], 0}) / r;
            const double turning = std::sqrt(serveSpeed * serveSpeed - radial * radial) / r;
            expected = decided + std::acos(motion::dot(now, then) / r / norm(then)) / turning;
        }
        startMoving = expected - moveTime;

        // Let the puck go, and see what happens.
        const auto handAt = [&](double t) { return plus(hand(anglesAt(t)), origin); };
        Puck puck{start, served};
        const double limit = std::max(expected + returnTime, hitTime + length(aim) / shotSpeed) + 0.5;
        for (double t = 0; t < limit; t += tick) {
            course_.push_back(puck);
            if (stopped) {
                if (t > std::max(*stopped, expected + returnTime) + 0.4) break;
                continue;
            }
            Vec2 next = plus(puck.position, puck.velocity, tick);
            if (std::abs(next[0]) > hx) {
                next[0] = sign(next[0]) * 2 * hx - next[0];
                puck.velocity[0] *= -1;
            }
            if (std::abs(next[1]) > hy) {
                if (std::abs(next[0]) < goalHalf - size.puckRadius / 2) {
                    goal = next[1] > 0;
                    stopped = t;
                    puck.velocity = {0, 0};
                } else {
                    next[1] = sign(next[1]) * 2 * hy - next[1];
                    puck.velocity[1] *= -1;
                }
            }
            const Vec2 m0 = handAt(t), m1 = handAt(t + tick);
            const Vec2 gap = plus(next, m1, -1);
            const double close = length(gap);
            const Vec2 n{gap[0] / close, gap[1] / close};
            const Vec2 moving{(m1[0] - m0[0]) / tick, (m1[1] - m0[1]) / tick};
            const double approach = dot(n, plus(puck.velocity, moving, -1));
            if (close < reach && approach < 0 && !stopped) {
                if (!struck) struck = t;
                puck.velocity = plus(puck.velocity, n, -2 * approach);
                next = plus(next, n, 2 * (reach - close));
            }
            puck.position = next;
        }
        duration = static_cast<double>(course_.size()) * tick;
    }

    Puck Round::at(double t) const {
        const int i = static_cast<int>(std::floor(t / tick + 1e-6));
        return course_[std::clamp(i, 0, static_cast<int>(course_.size()) - 1)];
    }

    Vec2 Round::posture(double along) const {
        const auto& path = along < 0 ? before_ : after_;
        const double x = std::min(static_cast<double>(path.size()) - 1.001, std::abs(along) * 100);
        const auto i = static_cast<std::size_t>(x);
        return plus(path[i], plus(path[i + 1], path[i], -1), x - static_cast<double>(i));
    }

    Vec2 Round::anglesAt(double t) const { return posture(timing(t, startMoving, speed_)); }

    Game::Game(const Table& size, Expects expects) {
        for (const auto& serve : serves) {
            rounds.emplace_back(serve, size, expects);
            rounds.back().from = duration;
            duration += rounds.back().duration;
        }
    }

    const Round& Game::roundAt(double t) const {
        for (std::size_t i = rounds.size(); i-- > 1;) {
            if (rounds[i].from <= t) return rounds[i];
        }
        return rounds.front();
    }

}// namespace motion
