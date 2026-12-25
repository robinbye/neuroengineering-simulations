// See flight.js, arm3d.js and catch.js in docs/air-hockey, where the same steps are
// explained in more detail.
#include "ball.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <stdexcept>

namespace motion {

    namespace {

        constexpr double pi = 3.14159265358979323846;

        double sign(double v) { return v < 0 ? -1 : 1; }
        double square(double v) { return v * v; }
        double cube(double v) { return v * v * v; }
        Vec4 mix(double a, const Vec4& u, double b, const Vec4& v) {
            return {a * u[0] + b * v[0], a * u[1] + b * v[1], a * u[2] + b * v[2], a * u[3] + b * v[3]};
        }
        Vec3 mix(double a, const Vec3& u, double b, const Vec3& v) { return add(scale(u, a), scale(v, b)); }
        Vec3 minus(const Vec3& a, const Vec3& b) { return mix(1, a, -1, b); }
        Vec4 times(const Vec4& v, double k) { return mix(k, v, 0, v); }
        double size(const Vec4& v) { return std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2] + v[3] * v[3]); }
        Vec3 cross(const Vec3& a, const Vec3& b) {
            return {a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]};
        }

    }// namespace

    // --- The ball ---

    namespace {

        struct Course {
            Vec3 to;
            double time;
        };

        /// From further away, the path is an enlarged copy of the one from 6 m.
        Course course(Throw name, double distance) {
            constexpr Vec3 hand{0.2, 0.55, -0.25};
            const auto towards = [&](const Vec3& to, double time) { return Course{to, time * std::sqrt(distance / nearby)}; };
            // At 45 degrees, and back at eye level after this share of the distance
            const auto across = [&](double range) { return Course{{0, distance * (1 - range), 0}, std::sqrt(2 * range * distance / gravity)}; };
            switch (name) {
                case Throw::Lob: return towards(hand, 1.1);
                case Throw::Fast: return towards(hand, 0.5);
                case Throw::High: return towards({0.35, 0.4, 0.2}, 1.1);
                case Throw::Chest: return towards({-0.1, 0.5, -0.2}, 0.5);
                case Throw::Wide: return towards({0.62, 0.4, 0.02}, 0.9);
                case Throw::Low: return towards({-0.08, 0.45, -0.52}, 0.8);
                case Throw::Past: return towards({1.2, -0.6, 0.1}, 0.9);
                case Throw::Short: return across(0.7);
                case Throw::Long: return across(1.3);
                case Throw::Eyes: break;
            }
            return across(1);
        }

        /// Whether a throw at 45 degrees is over. The others end where they are going.
        bool over(Throw name, const Vec3& at) {
            if (name == Throw::Short) return at[2] <= 0.05 - ballEyeHeight;
            if (name == Throw::Long) return at[1] <= 0.5;
            return norm(at) <= 0.5 || at[1] < 0;
        }

    }// namespace

    Vec3 mouth(double distance) { return {0, distance, 0}; }

    Vec3 launch(Throw name, double distance) {
        const auto [to, time] = course(name, distance);
        Vec3 velocity = scale(minus(to, mouth(distance)), 1 / time);
        velocity[2] += gravity * time / 2;
        return velocity;
    }

    Ball fly(Throw name, double t, double distance) {
        const Vec3 start = launch(name, distance);
        Vec3 position = add(mouth(distance), scale(start, t));
        position[2] -= gravity * t * t / 2;
        return {position, {start[0], start[1], start[2] - gravity * t}};
    }

    double flightTime(Throw name, double distance) {
        const double time = course(name, distance).time;
        if (name != Throw::Eyes && name != Throw::Short && name != Throw::Long) return time;
        double early = time / 2, late = 2 * time;
        for (int i = 0; i < 50; i++) {
            const double middle = (early + late) / 2;
            (over(name, fly(name, middle, distance).position) ? late : early) = middle;
        }
        return early;
    }

    Ball ball(Throw name, double t, double distance) {
        const double lasts = flightTime(name, distance);
        if (t <= lasts) return fly(name, t, distance);
        return {fly(name, lasts, distance).position, {0, 0, 0}};
    }

    Vec3 seemingAcceleration(const Vec3& point, const Vec3& velocity, const Vec3& real) {
        return add(real, illusoryAcceleration(point, velocity));
    }

    // --- The arm ---

    namespace {

        constexpr double L1 = upperArm, L2 = forearm, M1 = 2.52, M2 = 2.07, A1 = 0.142, A2 = 0.225;
        constexpr double I1 = 0.019 + M1 * A1 * A1 + M2 * L1 * L1;
        constexpr double I3 = 0.021 + M2 * A2 * A2;
        constexpr double I5 = M2 * L1 * A2;
        constexpr double I2 = 0.0026, I4 = 0.0013;// our own estimates

        Vec4 multiply(const Vec4& a, const Vec4& b) {
            return {a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
                    a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]};
        }

        /// Upper arm, bending direction and the elbow's axis.
        std::array<Vec3, 3> axes(const Vec4& q) {
            const auto [x, y, z, w] = q;
            return {Vec3{1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)},
                    Vec3{2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)},
                    Vec3{2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)}};
        }

        Vec4 fromAxes(const Vec3& a, const Vec3& b, const Vec3& c) {
            const double trace = a[0] + b[1] + c[2];
            Vec4 q;
            if (trace > 0) q = {b[2] - c[1], c[0] - a[2], a[1] - b[0], 1 + trace};
            else if (a[0] > b[1] && a[0] > c[2]) q = {1 + a[0] - b[1] - c[2], b[0] + a[1], c[0] + a[2], b[2] - c[1]};
            else if (b[1] > c[2]) q = {b[0] + a[1], 1 + b[1] - a[0] - c[2], c[1] + b[2], c[0] - a[2]};
            else q = {c[0] + a[2], c[1] + b[2], 1 + c[2] - a[0] - b[1], a[1] - b[0]};
            return times(q, 1 / size(q));
        }

        /// The turn from one posture to another, about the first one's axes, and the elbow's change.
        Vec4 difference(const Posture& from, const Posture& to) {
            const auto [x, y, z, w] = multiply({-from.q[0], -from.q[1], -from.q[2], from.q[3]}, to.q);
            const double s = std::sqrt(x * x + y * y + z * z);
            const double k = s < 1e-12 ? 2 * sign(w) : 2 * std::atan2(s * sign(w), std::abs(w)) / s;
            return {k * x, k * y, k * z, to.phi - from.phi};
        }

        /// The mass-inertia matrix, whose other entries are 0: J11, J12, J22, J33, J34, J44.
        std::array<double, 6> metric(double phi) {
            const double c = std::cos(phi), s = std::sin(phi);
            return {I2 + I3 * s * s + I4 * c * c, -s * (I5 + (I3 - I4) * c), I1 + I3 * c * c + I4 * s * s + 2 * I5 * c,
                    I1 + I3 + 2 * I5 * c, I3 + I5 * c, I3};
        }

        double inner(double phi, const Vec4& v, const Vec4& u) {
            const auto [a, b, c, d, e, f] = metric(phi);
            return v[0] * (a * u[0] + b * u[1]) + v[1] * (b * u[0] + c * u[1]) + v[2] * (d * u[2] + e * u[3]) + v[3] * (e * u[2] + f * u[3]);
        }

        /// Without muscle force and gravity (Euler's equations).
        Vec4 freeAcceleration(double phi, const Vec4& velocity) {
            const auto [w1, w2, w3, rate] = velocity;
            const auto [a, b, d, e, f, g] = metric(phi);
            const double c = std::cos(phi), s = std::sin(phi);
            const double da = 2 * (I3 - I4) * s * c;
            const double db = -c * I5 - (I3 - I4) * (c * c - s * s);
            const double dd = -da - 2 * I5 * s;
            const double m1 = a * w1 + b * w2, m2 = b * w1 + d * w2, m3 = e * w3 + f * rate;
            const double p1 = m2 * w3 - m3 * w2 - rate * (da * w1 + db * w2);
            const double p2 = m3 * w1 - m1 * w3 - rate * (db * w1 + dd * w2);
            const double p3 = m1 * w2 - m2 * w1 + rate * I5 * s * (2 * w3 + rate);
            const double p4 = (da * w1 * w1 + 2 * db * w1 * w2 + dd * w2 * w2) / 2 - I5 * s * (w3 * w3 + w3 * rate) + rate * I5 * s * w3;
            const double one = a * d - b * b, two = e * g - f * f;
            return {(d * p1 - b * p2) / one, (a * p2 - b * p1) / one, (g * p3 - f * p4) / two, (e * p4 - f * p3) / two};
        }

        template<std::size_t N>
        using Equations = std::array<std::array<double, N + 1>, N>;// coefficients and right-hand sides

        template<std::size_t N>
        std::array<double, N> solve(Equations<N> m) {
            for (std::size_t i = 0; i < N; i++) {
                std::size_t best = i;
                for (std::size_t j = i + 1; j < N; j++) {
                    if (std::abs(m[j][i]) > std::abs(m[best][i])) best = j;
                }
                std::swap(m[i], m[best]);
                for (std::size_t j = 0; j < N; j++) {
                    if (j == i) continue;
                    const double k = m[j][i] / m[i][i];
                    for (std::size_t c = i; c <= N; c++) m[j][c] -= k * m[i][c];
                }
            }
            std::array<double, N> found;
            for (std::size_t i = 0; i < N; i++) found[i] = m[i][N] / m[i][i];
            return found;
        }

        /// Newton's method for the starting velocity.
        std::optional<Vec4> search(const Posture& from, const Posture& to, Vec4 v, double exact) {
            const auto miss = [&](const Vec4& velocity) { return difference(freeMotion(from, velocity), to); };
            Vec4 e = miss(v);
            for (int i = 0; i < 8; i++) {
                const double before = size(e);
                if (before < exact) return v;
                Equations<4> m;
                for (int j = 0; j < 4; j++) {
                    Vec4 beside = v;
                    beside[j] += 1e-5;
                    const Vec4 slope = miss(beside);
                    for (int row = 0; row < 4; row++) m[row][j] = (slope[row] - e[row]) / 1e-5;
                    m[j][4] = e[j];
                }
                const Vec4 step = solve(m);
                double share = 1;
                Vec4 next, left;
                do {
                    next = mix(1, v, -share, step);
                    left = miss(next);
                    share /= 2;
                } while (!(size(left) < before) && share > 0.1);
                if (!(size(left) < before) || size(next) > 12) return std::nullopt;
                v = next;
                e = left;
            }
            return size(e) < exact ? std::optional(v) : std::nullopt;
        }

        /// The matrix that gives the hand's velocity from the arm's.
        std::array<Vec4, 3> jacobian(const Posture& at) {
            const auto [a, b, n] = axes(at.q);
            const double c = L2 * std::cos(at.phi), x = L1 + c, y = L2 * std::sin(at.phi);
            std::array<Vec4, 3> rows;
            for (int i = 0; i < 3; i++) rows[i] = {y * n[i], -x * n[i], x * b[i] - y * a[i], c * b[i] - y * a[i]};
            return rows;
        }

        Vec3 handVelocity(const Posture& at, const Vec4& v) {
            Vec3 result{};
            const auto rows = jacobian(at);
            for (int i = 0; i < 3; i++) {
                for (int j = 0; j < 4; j++) result[i] += rows[i][j] * v[j];
            }
            return result;
        }

    }// namespace

    Posture freeMotion(const Posture& from, const Vec4& velocity, int steps) {
        struct State {
            Vec4 q;
            double phi;
            Vec4 v;
        };
        const auto rate = [](const State& s) {
            const auto [x, y, z, w] = s.q;
            const auto [a, b, c, d] = s.v;
            return State{{(w * a + y * c - z * b) / 2, (w * b + z * a - x * c) / 2, (w * c + x * b - y * a) / 2, -(x * a + y * b + z * c) / 2},
                         d,
                         freeAcceleration(s.phi, s.v)};
        };
        const auto ahead = [](const State& s, const State& k, double f) {
            return State{mix(1, s.q, f, k.q), s.phi + f * k.phi, mix(1, s.v, f, k.v)};
        };
        const double h = 1. / steps;
        State s{from.q, from.phi, velocity};
        for (int i = 0; i < steps; i++) {
            const State k1 = rate(s), k2 = rate(ahead(s, k1, h / 2)), k3 = rate(ahead(s, k2, h / 2)), k4 = rate(ahead(s, k3, h));
            s = ahead(ahead(ahead(ahead(s, k1, h / 6), k2, h / 3), k3, h / 3), k4, h / 6);
        }
        return {times(s.q, 1 / size(s.q)), s.phi, s.v};
    }

    std::optional<Vec4> connect(const Posture& from, const Posture& to, const std::optional<Vec4>& guess, double exact) {
        if (guess) {
            if (const auto found = search(from, to, *guess, exact)) return found;
        }
        const Vec4 whole = difference(from, to);
        const int pieces = std::max(1, static_cast<int>(std::ceil(size(whole) / 0.5)));
        Vec4 v = times(whole, 1. / pieces);
        for (int i = 1; i <= pieces; i++) {
            const Vec4 part = times(whole, static_cast<double>(i) / pieces);
            const double angle = std::sqrt(part[0] * part[0] + part[1] * part[1] + part[2] * part[2]);
            const double k = angle < 1e-12 ? 0.5 : std::sin(angle / 2) / angle;
            const Posture at{multiply(from.q, {k * part[0], k * part[1], k * part[2], std::cos(angle / 2)}), from.phi + part[3]};
            const auto found = search(from, at, i > 1 ? times(v, i / (i - 1.)) : v, i < pieces ? 1e-2 : exact);
            if (!found) return std::nullopt;
            v = *found;
        }
        return v;
    }

    Joints joints(const Posture& at) {
        const auto [upper, bend, axis] = axes(at.q);
        return {scale(upper, L1), mix(L1 + L2 * std::cos(at.phi), upper, L2 * std::sin(at.phi), bend)};
    }

    std::optional<Posture> posture(const Vec3& hand, double swivel) {
        const double d = norm(hand);
        if (d <= std::abs(L1 - L2) || d >= L1 + L2) return std::nullopt;
        const Vec3 ahead = scale(hand, 1 / d);
        Vec3 down{ahead[2] * ahead[0], ahead[2] * ahead[1], ahead[2] * ahead[2] - 1};
        down = scale(down, 1 / norm(down));
        const Vec3 out = mix(std::cos(swivel), down, -std::sin(swivel), cross(ahead, down));
        const double c = (d * d + L1 * L1 - L2 * L2) / (2 * L1 * d), s = std::sqrt(1 - c * c);
        const Vec3 upper = mix(c, ahead, s, out), bend = mix(s, ahead, -c, out);
        return Posture{fromAxes(upper, bend, cross(upper, bend)), pi - std::acos((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2))};
    }

    // --- The player who catches ---

    namespace {

        constexpr double interval = 0.1;// s, for planning a submovement and for carrying it out
        constexpr double soonest = 0.1, longest = 1.5, fastest = 4;
        constexpr double palmSize = 0.03, slip = 0.05;
        constexpr double giveTime = 0.25, holdTime = 0.6, returnTime = 0.7;
        constexpr double bounceTick = 0.004;
        constexpr Vec3 headBack{0, 0.085, 0};// the middle of the head is behind the eyes

        Posture resting() { return *posture({0.02, 0.27, -0.32}, 0.2); }

        /// Where the player expects a ball to be `ahead` seconds from now.
        Ball expected(Foresees kind, const Ball& now, double ahead) {
            if (kind == Foresees::Looks) {
                const Vec3 before = geodesic(now.position, now.velocity, ahead - 1e-4), at = geodesic(now.position, now.velocity, ahead);
                return {at, scale(minus(at, before), 1e4)};
            }
            const double fall = kind == Foresees::Real ? gravity : 0;
            Vec3 at = add(now.position, scale(now.velocity, ahead));
            at[2] -= fall * ahead * ahead / 2;
            return {at, {now.velocity[0], now.velocity[1], now.velocity[2] - fall * ahead}};
        }

        /// Normally distributed numbers that are the same each time.
        class Random {
        public:
            explicit Random(int seed) : s_((static_cast<std::int64_t>(seed) * 7919 + 1) % 2147483647) {
                for (int i = 0; i < 5; i++) next();
            }
            double operator()() {
                const double far = std::sqrt(-2 * std::log(next()));
                return far * std::cos(2 * pi * next());
            }

        private:
            double next() { return static_cast<double>(s_ = s_ * 16807 % 2147483647) / 2147483647; }
            std::int64_t s_;
        };

        /// What the player believes at each look, from all looks so far.
        class Sight {
        public:
            Sight(Throw name, double error, double depth, int seed) : name_(name), error_(error), depth_(depth), random_(seed) {}

            Ball look(int now) {
                const double time = now * interval;
                Ball real = fly(name_, time);
                if (error_ == 0) return real;
                while (static_cast<int>(looks_.size()) <= now) {
                    const double then = static_cast<double>(looks_.size()) * interval;
                    const Vec3 position = fly(name_, then).position;
                    const double r = norm(position);
                    const Vec3 ahead = scale(position, 1 / r);
                    Vec3 slip;
                    for (double& off : slip) off = random_() * error_ * r;
                    Look look{then, {}, add(slip, scale(ahead, (depth_ / error_ - 1) * dot(slip, ahead)))};
                    for (int i = 0; i < 3; i++) {
                        for (int j = 0; j < 3; j++) look.weight[i][j] = ((i == j) + (square(error_ / depth_) - 1) * ahead[i] * ahead[j]) / (r * r);
                    }
                    looks_.push_back(look);
                }
                // Least squares: three equations for the offset now and three for its rate of change
                Equations<6> sums{};
                for (int k = 0; k <= now; k++) {
                    const auto& [then, weight, off] = looks_[k];
                    const double ago = then - time;
                    for (int i = 0; i < 3; i++) {
                        for (int j = 0; j < 3; j++) {
                            const double w = weight[i][j];
                            sums[i][j] += w;
                            sums[i][j + 3] += w * ago;
                            sums[i + 3][j] += w * ago;
                            sums[i + 3][j + 3] += w * ago * ago;
                            sums[i][6] += w * off[j];
                            sums[i + 3][6] += w * ago * off[j];
                        }
                    }
                }
                const auto found = solve(sums);
                for (int i = 0; i < 3; i++) {
                    real.position[i] += found[i];
                    real.velocity[i] += found[i + 3];
                }
                return real;
            }

        private:
            struct Look {
                double time;
                std::array<Vec3, 3> weight;
                Vec3 off;
            };
            Throw name_;
            double error_, depth_;
            Random random_;
            std::vector<Look> looks_;
        };

        /// Postures that a right arm can take without going through the body or bending too far.
        bool possible(const Posture& at, const Vec3& hand) {
            if (hand[1] < 0.2 || at.phi < 0.12 || at.phi > 2.45) return false;
            const Vec3 elbow = joints(at).elbow;
            return elbow[2] < 0.12 && (elbow[1] > 0.1 || elbow[0] > -0.03) && elbow[1] > -0.2;
        }

        /// Metric acceleration squared, added up over a movement that ends at rest.
        double effort(double phi, const Vec4& x, const Vec4& v, double time) {
            return 12 * inner(phi, x, x) / cube(time) + 12 * inner(phi, x, v) / square(time) + 4 * inner(phi, v, v) / time;
        }

        /// The start of a movement, seen from its goal, in geodesic coordinates.
        std::optional<std::pair<Vec4, Vec4>> fromGoal(const Posture& goal, const Posture& state, const std::optional<Vec4>& guess) {
            const auto x = connect(goal, state, guess, 1e-7);
            if (!x) return std::nullopt;
            if (state.velocity == Vec4{}) return std::pair{*x, Vec4{}};
            constexpr double h = 1e-3;
            const auto later = connect(goal, freeMotion(state, times(state.velocity, h), 1), x, 1e-9);
            const auto earlier = connect(goal, freeMotion(state, times(state.velocity, -h), 1), x, 1e-9);
            if (!later || !earlier) return std::nullopt;
            return std::pair{*x, mix(1 / (2 * h), *later, -1 / (2 * h), *earlier)};
        }

        /// One way to catch the ball: at a moment and with a swivel angle.
        std::optional<CatchPlan> option(const Posture& state, const Ball& ball, double swivel, double time, double radius, const std::optional<Vec4>& guess) {
            const Vec3 hand = handFor(ball, radius);
            const auto goal = posture(hand, swivel);
            if (!goal || !possible(*goal, hand)) return std::nullopt;
            if (norm(minus(hand, joints(state).hand)) > fastest * time) return std::nullopt;
            const auto start = fromGoal(*goal, state, guess);
            if (!start) return std::nullopt;
            const auto& [x, v] = *start;
            return CatchPlan{*goal, x, v, time, swivel, ball, effort(goal->phi, x, v, time)};
        }

        /// The easiest way to catch the ball where the player expects it.
        std::optional<CatchPlan> plan(const Posture& state, const Ball& seen, Foresees foresees, double radius, double delay) {
            std::optional<CatchPlan> best;
            std::optional<Vec4> near;// the answer for a similar movement, which saves time
            const auto attempt = [&](double time, double swivel, const std::optional<Vec4>& guess) {
                if (time < soonest || time > longest) return;
                const auto found = option(state, expected(foresees, seen, time + delay), swivel, time, radius, guess);
                near = found ? std::optional(found->x) : std::nullopt;
                if (found && (!best || found->effort < best->effort)) best = found;
            };
            double step = 0;// the ball moves 6 cm from one moment to the next
            for (double time = soonest; time <= longest; time += step) {
                const Ball ball = expected(foresees, seen, time + delay);
                const Vec3 hand = handFor(ball, radius);
                step = std::min(0.04, std::max(0.005, 0.06 / norm(ball.velocity)));
                if (norm(hand) > L1 + L2 || hand[1] < 0.2) continue;
                for (double swivel = -0.6; swivel < 1.9; swivel += 0.3) attempt(time, swivel, std::optional(near));
            }
            if (!best) return std::nullopt;
            constexpr std::array<std::array<int, 2>, 8> around{{{-1, 0}, {1, 0}, {0, -1}, {0, 1}, {-1, -1}, {1, 1}, {-1, 1}, {1, -1}}};
            for (double dt = 0.006, ds = 0.15; ds > 0.002; dt /= 2, ds /= 2) {
                const CatchPlan middle = *best;
                for (const auto& [i, j] : around) attempt(middle.time + i * dt, middle.swivel + j * ds, middle.x);
            }
            return best;
        }

        /// The arm's velocity after a ball has stuck to the hand.
        Vec4 impact(const Posture& state, const Vec3& ballVelocity, double mass) {
            const auto rows = jacobian(state);
            const auto [a, b, c, d, e, f] = metric(state.phi);
            const std::array<Vec4, 4> m{Vec4{a, b, 0, 0}, Vec4{b, c, 0, 0}, Vec4{0, 0, d, e}, Vec4{0, 0, e, f}};
            Equations<4> sums{};
            for (int i = 0; i < 4; i++) {
                for (int j = 0; j < 4; j++) {
                    sums[i][j] = m[i][j];
                    for (const auto& row : rows) sums[i][j] += mass * row[i] * row[j];
                    sums[i][4] += m[i][j] * state.velocity[j];
                }
                for (int k = 0; k < 3; k++) sums[i][4] += mass * rows[k][i] * ballVelocity[k];
            }
            return solve(sums);
        }

        /// Three directions that move with the hand: along the forearm, the elbow's axis, and across both.
        std::array<Vec3, 3> handAxes(const Posture& at) {
            const auto [upper, bend, axis] = axes(at.q);
            const double c = std::cos(at.phi), s = std::sin(at.phi);
            return {mix(c, upper, s, bend), axis, mix(c, bend, -s, upper)};
        }

        /// What a ball does that was not caught: it bounces off the head, the floor and the wall behind.
        std::vector<Ball> bounces(const Ball& start, double radius, double time) {
            auto [p, v] = start;
            const double head = 0.1 + radius;
            std::vector<Ball> course;
            for (double t = 0; t < time; t += bounceTick) {
                const Vec3 out = add(p, headBack);
                const Vec3 n = scale(out, 1 / norm(out));
                const double inward = dot(v, n);
                if (norm(out) < head + 0.01 && inward < 0) v = scale(mix(1, v, -1.6 * inward, n), 0.6);
                if (p[2] <= radius - ballEyeHeight && v[2] < 0) v = {0.8 * v[0], 0.8 * v[1], -0.7 * v[2]};
                if (p[1] < -1.8 && v[1] < 0) v = {0.8 * v[0], -0.6 * v[1], 0.8 * v[2]};
                v[2] -= gravity * bounceTick;
                p = add(p, scale(v, bounceTick));
                p[2] = std::max(p[2], radius - ballEyeHeight);
                course.push_back({p, v});
            }
            return course;
        }

        double smooth(double s) { return 3 * s * s - 2 * cube(s); }

    }// namespace

    Vec3 handFor(const Ball& ball, double radius) {
        return minus(add(ball.position, scale(ball.velocity, (radius + palmSize) / norm(ball.velocity))), shoulderPlace);
    }

    Posture along(const CatchPlan& plan, double t) {
        const double time = plan.time, s = std::clamp(t / time, 0., 1.);
        const double a = 1 - smooth(s), da = (6 * s * s - 6 * s) / time;
        const double b = time * (s - 2 * s * s + cube(s)), db = 1 - 4 * s + 3 * s * s;
        const auto place = [&](double p, double q) { return freeMotion(plan.goal, mix(p, plan.x, q, plan.v)); };
        constexpr double h = 1e-4;
        Posture at = place(a, b);
        at.velocity = times(difference(place(a - h * da, b - h * db), place(a + h * da, b + h * db)), 1 / (2 * h));
        return at;
    }

    Catch::Catch(const Attempt& chosen) : choices(chosen), closest(std::numeric_limits<double>::infinity()) {
        const auto& [name, foresees, corrects, radius, error, depth, seed] = choices;
        Sight sight(name, error, depth, seed);
        const auto passed = [&](const Vec3& at) {
            return at[2] < radius - ballEyeHeight || at[1] < -0.8 || norm(add(at, headBack)) < 0.1 + radius;
        };
        constexpr double tick = 0.002;
        constexpr int ticksPerPlan = 50;
        end = std::numeric_limits<double>::infinity();
        for (int i = 1; std::isinf(end); i++) {
            const double t = i * tick;
            // Looking and planning takes one interval. Then the movement begins.
            if (i % ticksPerPlan == 0 && (corrects || plans.empty())) {
                const double from = t + interval;
                const Ball seen = sight.look(i / ticksPerPlan);
                if (auto next = plan(armBefore(from), seen, foresees, radius, interval)) {
                    next->from = from;
                    next->looked = t;
                    next->seen = seen;
                    plans.push_back(*next);
                }
            }
            const Ball now = fly(name, t);
            const Vec3 off = minus(handFor(now, radius), joints(armBefore(t)).hand);
            const double gap = norm(off);
            closest = std::min(closest, gap);
            const double forward = dot(off, now.velocity) / norm(now.velocity);// past the palm if positive
            const double aside = std::sqrt(std::max(0., gap * gap - forward * forward));
            if (forward >= 0 && forward < 0.06 && aside < slip) {
                caught = t;
                end = t;
            } else if (passed(now.position)) {
                end = t;
            }
        }

        // Afterwards the arm gives way, holds the ball and goes back.
        last_ = armBefore(end);
        push_ = caught ? impact(last_, fly(name, end).velocity, radius < 0.06 ? 0.058 : 0.43) : last_.velocity;
        give_ = std::min(giveTime, 2 * 0.08 / (norm(handVelocity(last_, push_)) + 1e-9));
        const auto back = connect(giving(1), resting());
        if (!back) throw std::runtime_error("The arm finds no way back to rest.");
        back_ = *back;
        settled_ = end + giveTime + holdTime;
        duration = settled_ + returnTime;

        // A caught ball stays where it is in the hand. A missed one bounces on.
        if (caught) {
            const Posture at = arm(end);
            const Vec3 off = minus(minus(fly(name, end).position, shoulderPlace), joints(at).hand);
            const auto directions = handAxes(at);
            for (int i = 0; i < 3; i++) inHand_[i] = dot(directions[i], off);
        } else {
            rolling_ = bounces(fly(name, end), radius, duration - end);
        }
    }

    Posture Catch::armBefore(double t) const {
        for (auto p = plans.rbegin(); p != plans.rend(); ++p) {
            if (p->from <= t) return along(*p, t - p->from);
        }
        return resting();
    }

    Posture Catch::giving(double share) const { return freeMotion(last_, times(push_, give_ * (share - share * share / 2))); }

    Posture Catch::arm(double t) const {
        if (t <= end) return armBefore(t);
        if (t < settled_) return giving(std::min(1., (t - end) / give_));
        return freeMotion(giving(1), times(back_, smooth(std::min(1., (t - settled_) / returnTime))));
    }

    Vec3 Catch::palm(double t) const {
        Vec3 facing{0, 0.8, 0.6};
        for (std::size_t i = 0; i < plans.size(); i++) {
            const auto& p = plans[i];
            if (p.from > t) break;
            double until = std::min(t, end);
            if (i + 1 < plans.size()) until = std::min(until, plans[i + 1].from);
            const double s = smooth(std::min(1., std::max(0., until - p.from) / std::min(p.time, 0.3)));
            const Vec3 goal = scale(p.ball.velocity, -1 / norm(p.ball.velocity));
            const Vec3 mixed = mix(1 - s, facing, s, goal);
            const double n = norm(mixed);
            facing = scale(mixed, 1 / (n > 0 ? n : 1));
        }
        return facing;
    }

    Ball Catch::ball(double t) const {
        if (t <= end) return fly(choices.name, t);
        if (!caught) return rolling_[std::min(rolling_.size() - 1, static_cast<std::size_t>((t - end) / bounceTick))];
        const Posture at = arm(t);
        const auto directions = handAxes(at);
        Vec3 place = add(joints(at).hand, shoulderPlace);
        for (int i = 0; i < 3; i++) place = add(place, scale(directions[i], inHand_[i]));
        return {place, {0, 0, 0}};
    }

    const CatchPlan* Catch::planAt(double t) const {
        if (t > end) return nullptr;
        for (auto p = plans.rbegin(); p != plans.rend(); ++p) {
            if (p->from <= t) return &*p;
        }
        return nullptr;
    }

    Vec3 Catch::belief(const CatchPlan& plan, double t) const {
        return expected(choices.foresees, plan.seen, t - plan.looked).position;
    }

}// namespace motion
