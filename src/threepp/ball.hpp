// The ball in the air, and the player who catches it. This is flight.js, arm3d.js
// and catch.js of docs/air-hockey in C++, for the desktop program, and
// src/python/tests/test_air_hockey.py checks that they agree. No drawing here.
// The JavaScript files explain the model. Units and directions are as in motion.hpp.
#ifndef AIR_HOCKEY_BALL_HPP
#define AIR_HOCKEY_BALL_HPP

#include "motion.hpp"

#include <optional>
#include <vector>

namespace motion {

    using Vec4 = std::array<double, 4>;

    // --- The ball ---

    constexpr double gravity = 9.81;
    constexpr double ballEyeHeight = 1.6;// above the floor
    constexpr double nearby = 6;         // from the machine to the eyes

    /// Lob, Fast, Eyes, Past, Short and Long are for watching. High, Chest, Eyes, Wide and Low can be caught.
    enum class Throw { Lob,
                       Fast,
                       Eyes,
                       Past,
                       High,
                       Chest,
                       Wide,
                       Low,
                       Short,
                       Long };

    struct Ball {
        Vec3 position, velocity;
    };

    Vec3 mouth(double distance = nearby);// where the ball leaves the machine
    Vec3 launch(Throw name, double distance = nearby);
    Ball fly(Throw name, double t, double distance = nearby);// whatever is in the way
    double flightTime(Throw name, double distance = nearby);
    Ball ball(Throw name, double t, double distance = nearby);// stays where it is after its flight
    Vec3 seemingAcceleration(const Vec3& point, const Vec3& velocity, const Vec3& real);

    // --- The arm with four joint angles ---

    struct Posture {
        Vec4 q;    // rotation of the upper arm as a quaternion, x, y, z, w
        double phi;// elbow angle, 0 when straight
        Vec4 velocity{};
    };
    struct Joints {
        Vec3 elbow, hand;// from the shoulder
    };

    constexpr Vec3 shoulderPlace{0.21, 0, -0.18};// from the egocentre
    Joints joints(const Posture& at);
    std::optional<Posture> posture(const Vec3& hand, double swivel);
    Posture freeMotion(const Posture& from, const Vec4& velocity, int steps = 12);
    std::optional<Vec4> connect(const Posture& from, const Posture& to, const std::optional<Vec4>& guess = std::nullopt, double exact = 1e-9);

    // --- The player who catches ---

    /// How the player expects the ball to go on: as it does, without gravity, or as it looks.
    enum class Foresees { Real,
                          Straight,
                          Looks };

    struct CatchPlan {
        Posture goal;
        Vec4 x, v;// the way back from the goal, and its rate, in geodesic coordinates
        double time, swivel;
        Ball ball;// where the player expects to catch it
        double effort;
        double from = 0, looked = 0;// when it begins, and when the player looked
        Ball seen{};
    };

    /// The arm on the way to the goal, `t` seconds after the start.
    Posture along(const CatchPlan& plan, double t);
    /// Where the hand must be to catch a ball, from the shoulder.
    Vec3 handFor(const Ball& ball, double radius);

    struct Attempt {
        Throw name = Throw::High;
        Foresees foresees = Foresees::Real;
        bool corrects = true;
        double radius = 0.0335;
        double error = 0, depth = error;// of what is seen, across the line of sight and along it: shares of the distance
        int seed = 1;
    };

    /// One throw and the attempt to catch the ball.
    class Catch {
    public:
        explicit Catch(const Attempt& choices);

        [[nodiscard]] Posture arm(double t) const;
        [[nodiscard]] Vec3 palm(double t) const;// the way that it faces
        [[nodiscard]] Ball ball(double t) const;
        [[nodiscard]] const CatchPlan* planAt(double t) const;
        /// Where the player expects the ball at time t, according to a plan.
        [[nodiscard]] Vec3 belief(const CatchPlan& plan, double t) const;

        Attempt choices;
        std::vector<CatchPlan> plans;
        std::optional<double> caught;
        double end = 0, closest, duration;// `closest` is the smallest distance from the right place

    private:
        [[nodiscard]] Posture armBefore(double t) const;
        [[nodiscard]] Posture giving(double share) const;

        Posture last_{};
        Vec4 push_{}, back_{};
        double give_ = 0, settled_ = 0;
        Vec3 inHand_{};
        std::vector<Ball> rolling_;
    };

}// namespace motion

#endif// AIR_HOCKEY_BALL_HPP
