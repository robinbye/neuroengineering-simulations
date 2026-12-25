// The realistic air hockey scene, drawn with threepp: a room, the table, the
// observer and the puck. The egocentre is the origin and z is up, as in
// docs/air-hockey/geometry.js. Lengths are in metres.
#ifndef AIR_HOCKEY_ROOM_HPP
#define AIR_HOCKEY_ROOM_HPP

#include "threepp/core/InstancedBufferGeometry.hpp"
#include "threepp/lights/SpotLight.hpp"
#include "threepp/threepp.hpp"

#include <array>
#include <memory>
#include <optional>
#include <string>
#include <vector>

struct TableSize {
    float scale, halfWidth, halfLength, height;
};

/// Segment lengths of the arm, and the height of its joints above the table.
struct ArmSize {
    float upper, fore, height;
};

/// An RGBA picture, with the top row first.
struct Picture {
    std::vector<unsigned char> pixels;
    unsigned int width, height;
};

/// Many line segments with a width in pixels. OpenGL itself draws lines only
/// one pixel wide in most browsers.
class Ribbons {
public:
    Ribbons(int capacity, const threepp::Color& colour, float width, float opacity);

    /// Segments as x, y, z of the start and of the end.
    void set(const float* values, int segments);
    void fit(float width, float height, float thickness);

    std::shared_ptr<threepp::Mesh> mesh;

private:
    int capacity_;
    float width_;
    std::shared_ptr<threepp::InstancedBufferGeometry> geometry_;
    std::shared_ptr<threepp::ShaderMaterial> material_;
};

class Room {
public:
    enum Line { Thin, Thick, Gaze, Real, Steady, Reach, LineCount };
    enum Beads { RealBeads, SteadyBeads, BeadsCount };
    enum View { Outside, Eye };
    /// Watching the puck, hitting it, watching a ball in the air without a table, or catching it.
    enum Scenery { Watching, Playing, Throwing, Catching };
    enum Arrow { Seeming, Gravity, ArrowCount };

    Room(threepp::GLRenderer& renderer, Picture floor, Picture field);

    void arrange(float eyeHeight, const TableSize& size, const threepp::Vector3& centre, Scenery scenery, const ArmSize& arm);
    /// The machine that throws the ball, which leaves it at `mouth`. If that is far away,
    /// the scene is a field instead of a room, and small things in it are drawn larger.
    void placeMachine(const threepp::Vector3& mouth, const threepp::Vector3& direction, float ballRadius);

    /// Moves the puck, or the ball.
    void movePuck(const threepp::Vector3& at);
    /// The light curves have 36 lines, and every ninth one is thick.
    static constexpr int fanDotCapacity = 36 * 48;
    void setLine(Line line, const float* values, int segments) { lines_[line]->set(values, segments); }
    void setBeads(Beads beads, const float* values, int count);
    /// Dots on the light curves, as x, y, z and the number of the curve that each is on.
    void setFanDots(const float* values, int count);
    void poseArm(const threepp::Vector3& shoulder, const threepp::Vector3& elbow, const threepp::Vector3& hand);
    /// The arm that catches. The palm faces along `facing`, and `grip` goes from 0 (open) to 1 (closed).
    void poseCatch(const threepp::Vector3& shoulder, const threepp::Vector3& elbow, const threepp::Vector3& hand,
                   const threepp::Vector3& facing, float grip);
    void markSpot(const std::optional<threepp::Vector3>& at, float radius, const threepp::Vector3& facing = {0, 0, 1});
    void setArrow(Arrow which, const std::optional<threepp::Vector3>& arrow);

    void aim(View view, const threepp::Vector3& from, const threepp::Vector3& to);
    /// `left` is the distance from the left edge of the window, for two views side by side.
    void draw(View view, int width, int height, float thickness, int left = 0);

    /// Where a point lands in the outside view, from -1 to 1 rightwards and upwards.
    threepp::Vector2 onScreen(const threepp::Vector3& point) const;
    /// The point on the table's surface that is drawn at such a place.
    std::optional<threepp::Vector3> onTable(const threepp::Vector2& place) const;

private:
    struct Limb;
    struct PlayingArm;
    struct CatchingArm;
    struct Pointer {
        std::shared_ptr<threepp::Group> group;
        std::shared_ptr<threepp::Mesh> shaft, head;
    };

    std::shared_ptr<threepp::Group> table(const TableSize& size, bool withMallets);
    std::shared_ptr<threepp::Group> observer(float floor, Scenery scenery) const;
    std::shared_ptr<threepp::Group> walls(const std::shared_ptr<threepp::Texture>& boards) const;
    std::shared_ptr<threepp::Group> field() const;
    void goOutside(float enlarged);

    threepp::GLRenderer& renderer_;
    std::shared_ptr<threepp::Texture> field_;
    std::shared_ptr<threepp::Scene> scene_ = threepp::Scene::create();
    std::shared_ptr<threepp::Group> place_ = threepp::Group::create();// moves with the table when the eyes do
    std::shared_ptr<threepp::Group> walls_, outside_, furniture_, rim_, person_, machine_;
    std::shared_ptr<threepp::Mesh> puck_, ball_, spot_, ballShade_;
    std::shared_ptr<threepp::SpotLight> lamp_;
    std::array<Pointer, ArrowCount> arrows_;
    std::shared_ptr<PlayingArm> arm_;
    std::shared_ptr<CatchingArm> catcher_;
    std::array<std::unique_ptr<Ribbons>, LineCount> lines_;
    std::array<std::shared_ptr<threepp::InstancedMesh>, BeadsCount> beads_;
    std::shared_ptr<threepp::InstancedMesh> fanDots_;
    std::array<std::shared_ptr<threepp::PerspectiveCamera>, 2> cameras_;
    float scale_ = 0;
    float enlarged_ = 1;// how much larger the scene is than the room
    float ballRadius_ = 1;
    Scenery scenery_ = Watching;
};

#endif// AIR_HOCKEY_ROOM_HPP
