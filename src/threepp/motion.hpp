// How the puck and the arm move, and how the puck looks from the eyes. This is
// docs/air-hockey/geometry.js and arm.js in C++, for the desktop program, and
// src/python/tests/test_air_hockey.py checks that the two agree. No drawing here.
// The egocentre is the origin, x is to the right, y straight ahead and z up.
// Lengths are in metres and angles in radians.
#ifndef AIR_HOCKEY_MOTION_HPP
#define AIR_HOCKEY_MOTION_HPP

#include <array>
#include <optional>
#include <vector>

namespace motion {

    using Vec2 = std::array<double, 2>;
    using Vec3 = std::array<double, 3>;

    double norm(const Vec3& a);
    double dot(const Vec3& a, const Vec3& b);
    Vec3 add(const Vec3& a, const Vec3& b);
    Vec3 scale(const Vec3& a, double k);

    // --- Perceived visual space (2018 paper) ---

    enum class Plane { Normal,
                       Vertical };

    /// 36 unit velocities, 10 degrees apart, at right angles to the line of sight
    /// (Figure 6) or in the vertical plane (Figure 7a).
    std::vector<Vec3> fan(Plane plane, const Vec3& point);

    /// The point reached after time t on the geodesic that leaves `point` with `velocity`.
    Vec3 geodesic(const Vec3& point, const Vec3& velocity, double t);

    /// The acceleration that something seems to have although its real velocity is constant.
    Vec3 illusoryAcceleration(const Vec3& point, const Vec3& velocity);

    // --- The table and the puck ---

    struct Table {
        double scale, halfWidth, halfLength, height, puckRadius;
    };
    Table table(double scale);

    enum class Path { Bank,
                      Towards,
                      Across };

    struct Puck {
        Vec2 position, velocity;
    };

    double period(Path path, const Table& size);
    Puck puck(Path path, double t, const Table& size);
    Vec3 tableCentre(double eyeHeight, const Table& size);

    // --- The arm (2015 paper). Joint angles are shoulder and elbow. ---

    constexpr double upperArm = 0.30, forearm = 0.345;
    constexpr double armHeight = 0.09;           // of the arm's plane above the table
    constexpr double playerEyeHeight = 0.09 + 0.18;// the shoulder is 0.18 m below the eyes

    Vec2 elbowAt(const Vec2& angles);
    Vec2 hand(const Vec2& angles);
    Vec3 playerTableCentre(const Table& size);
    Vec2 shoulder(const Table& size);// from the middle of the table

    struct Serve {
        double from;
        int bank;
        double hitAt;
    };

    enum class Expects { Real,
                         Looks };

    /// One serve and the attempt to hit it.
    class Round {
    public:
        Round(const Serve& serve, const Table& size, Expects expects);

        [[nodiscard]] Puck at(double t) const;
        [[nodiscard]] Vec2 anglesAt(double t) const;

        double from = 0;// when it starts, in the game
        double duration, hitTime, expected, startMoving, decided;
        bool goal = false;
        std::optional<double> struck, stopped;
        Vec2 target;           // where the player expects to hit the puck
        std::vector<Vec2> plan;// joint angles from rest to the hit

    private:
        [[nodiscard]] Vec2 posture(double along) const;

        double speed_;
        std::vector<Vec2> before_, after_;
        std::vector<Puck> course_;
    };

    /// All serves, one after the other.
    struct Game {
        std::vector<Round> rounds;
        double duration = 0;

        Game(const Table& size, Expects expects);
        [[nodiscard]] const Round& roundAt(double t) const;
    };

}// namespace motion

#endif// AIR_HOCKEY_MOTION_HPP
