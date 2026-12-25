#include "room.hpp"

#include "threepp/core/InstancedBufferGeometry.hpp"
#include "threepp/extras/core/Shape.hpp"
#include "threepp/extras/curves/SplineCurve.hpp"
#include "threepp/geometries/CapsuleGeometry.hpp"
#include "threepp/geometries/ExtrudeGeometry.hpp"
#include "threepp/geometries/LatheGeometry.hpp"
#include "threepp/geometries/TorusGeometry.hpp"
#include "threepp/lights/HemisphereLight.hpp"
#include "threepp/lights/SpotLight.hpp"
#include "threepp/materials/MeshPhysicalMaterial.hpp"
#include "threepp/materials/ShaderMaterial.hpp"
#include "threepp/objects/InstancedMesh.hpp"
#include "threepp/renderers/gl/PMREMGenerator.hpp"

#include <algorithm>
#include <cmath>

using namespace threepp;

namespace {

    constexpr float pi = math::PI;
    constexpr int observerLayer = 1;// left out of the view through the observer's eyes

    using Physical = MeshPhysicalMaterial::Params;
    using Standard = MeshStandardMaterial::Params;

    std::shared_ptr<MeshStandardMaterial> matt(int colour, float roughness, float metalness = 0) {
        return MeshStandardMaterial::create(Standard().color(colour).roughness(roughness).metalness(metalness));
    }

    std::shared_ptr<MeshBasicMaterial> plain(int colour, bool toneMapped = false) {
        auto material = MeshBasicMaterial::create(MeshBasicMaterial::Params().color(colour));
        material->toneMapped = toneMapped;
        return material;
    }

    std::shared_ptr<Texture> texture(Picture picture, float repeat) {
        auto map = Texture::create(Image(std::move(picture.pixels), picture.width, picture.height));
        map->colorSpace = ColorSpace::sRGB;
        map->wrapS = map->wrapT = TextureWrapping::Repeat;
        map->repeat.set(repeat, repeat);
        map->anisotropy = 8;
        map->needsUpdate();
        return map;
    }

    std::shared_ptr<Mesh> solid(const std::shared_ptr<BufferGeometry>& geometry, const std::shared_ptr<Material>& material,
                                const Vector3& at, Object3D& parent, bool castShadow = true) {
        auto mesh = Mesh::create(geometry, material);
        mesh->position.copy(at);
        mesh->castShadow = castShadow;
        mesh->receiveShadow = true;
        parent.add(mesh);
        return mesh;
    }

    /// threepp's shapes stand along y, and here z is up.
    std::shared_ptr<BufferGeometry> upright(std::shared_ptr<BufferGeometry> geometry) {
        geometry->rotateX(pi / 2);
        return geometry;
    }

    /// A box with rounded edges, standing on its base.
    std::shared_ptr<BufferGeometry> roundedBox(float x, float y, float z, float radius) {
        Shape shape;
        const float a = x / 2 - radius, b = y / 2 - radius;
        shape.absarc(a, b, radius, 0, pi / 2);
        shape.absarc(-a, b, radius, pi / 2, pi);
        shape.absarc(-a, -b, radius, pi, 1.5f * pi);
        shape.absarc(a, -b, radius, 1.5f * pi, 2 * pi);
        const float bevel = std::min(0.008f, z / 4);
        ExtrudeGeometry::Options options;
        options.depth = z - 2 * bevel;
        options.bevelEnabled = true;
        options.bevelSize = bevel;
        options.bevelThickness = bevel;
        options.bevelOffset = -bevel;
        options.bevelSegments = 3;
        options.curveSegments = 8;
        auto geometry = ExtrudeGeometry::create({shape}, options);
        geometry->translate(0, 0, bevel);
        return geometry;
    }

    std::shared_ptr<Mesh> mallet(int colour, const Vector3& at, Object3D& parent) {
        const std::vector<Vector2> profile{{0.0, 0.0}, {0.046, 0.0}, {0.048, 0.004}, {0.048, 0.018}, {0.044, 0.024}, {0.022, 0.026}, {0.016, 0.034}, {0.015, 0.052}, {0.018, 0.062}, {0.012, 0.072}, {0.0, 0.074}};
        return solid(upright(LatheGeometry::create(profile, 40)),
                     MeshPhysicalMaterial::create(Physical().color(colour).roughness(0.3f).metalness(0).clearcoat(0.8f)), at, parent);
    }

    /// A limb with round ends, thickness r1 at the start and r2 at the end.
    void limb(const std::shared_ptr<Material>& material, const Vector3& from, const Vector3& to, float r1, float r2, Object3D& parent) {
        const Vector3 along = to - from;
        const Vector3 middle = (from + to) * 0.5f;
        const auto mesh = solid(CylinderGeometry::create(r2, r1, along.length(), 24), material, middle, parent);
        mesh->quaternion.setFromUnitVectors(Vector3(0, 1, 0), along.clone().normalize());
        solid(SphereGeometry::create(r1, 24, 16), material, from, parent);
        solid(SphereGeometry::create(r2, 24, 16), material, to, parent);
    }

    /// Light from a lamp and a window, for reflections in shiny surfaces.
    std::shared_ptr<Texture> surroundings(GLRenderer& renderer) {
        const auto scene = Scene::create();
        const auto add = [&](const Vector3& size, const Vector3& at, int colour, float strength) {
            auto material = MeshBasicMaterial::create(MeshBasicMaterial::Params().color(Color(colour).multiplyScalar(strength)));
            material->side = Side::Double;
            auto mesh = Mesh::create(BoxGeometry::create(size.x, size.y, size.z), material);
            mesh->position.copy(at);
            scene->add(mesh);
        };
        add({9, 9, 5}, {0, 0, 0}, 0x8d8a86, 1.1f);
        add({0.5, 2, 0.05}, {0, 0.6, 2.2}, 0xffe9c8, 5);
        add({0.05, 3, 1.8}, {-4.3, 1, 0.5}, 0xcfe2ff, 5);
        return PMREMGenerator(renderer).fromScene(*scene, 0.03f);
    }

    void onLayer(Object3D& group, int layer) {
        group.traverse([&](Object3D& part) { part.layers.set(layer); });
    }

    /// Takes a group out of the scene and frees what it holds on the graphics card.
    void discard(const std::shared_ptr<Group>& group) {
        if (!group) return;
        group->removeFromParent();
        group->traverse([](Object3D& part) {
            if (part.geometry()) part.geometry()->dispose();
            if (part.material()) part.material()->dispose();
        });
    }

}// namespace

Ribbons::Ribbons(int capacity, const Color& colour, float width, float opacity)
    : capacity_(capacity), width_(width), geometry_(InstancedBufferGeometry::create()), material_(ShaderMaterial::create()) {
    geometry_->setAttribute("position", FloatBufferAttribute::create({0.f, -1.f, 0.f, 1.f, -1.f, 0.f, 1.f, 1.f, 0.f, 0.f, 1.f, 0.f}, 3));
    geometry_->setIndex(std::vector<unsigned int>{0, 1, 2, 0, 2, 3});
    for (const auto name : {"from", "to"}) {
        auto values = InstancedBufferAttribute::create(std::vector<float>(capacity * 3), 3);
        values->setUsage(DrawUsage::Dynamic);
        geometry_->setAttribute(name, std::move(values));
    }
    material_->transparent = true;
    material_->depthWrite = false;
    material_->side = Side::Double;
    material_->uniforms["size"].setValue(Vector2(1, 1));
    material_->uniforms["width"].setValue(width);
    material_->uniforms["colour"].setValue(colour);
    material_->uniforms["opacity"].setValue(opacity);
    material_->vertexShader = R"(
        attribute vec3 from; attribute vec3 to;
        uniform vec2 size; uniform float width;
        void main() {
            vec4 a = modelViewMatrix * vec4(from, 1.0), b = modelViewMatrix * vec4(to, 1.0);
            float near = -0.05; // cut off what is behind the camera
            if (a.z > near && b.z > near) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
            if (a.z > near) a = mix(b, a, (near - b.z) / (a.z - b.z));
            if (b.z > near) b = mix(a, b, (near - a.z) / (b.z - a.z));
            a = projectionMatrix * a; b = projectionMatrix * b;
            vec2 along = (b.xy / b.w - a.xy / a.w) * size;
            along = length(along) > 1e-6 ? normalize(along) : vec2(1.0, 0.0);
            vec4 p = position.x < 0.5 ? a : b;
            p.xy += vec2(-along.y, along.x) * position.y * width / size * p.w;
            gl_Position = p;
        })";
    material_->fragmentShader = R"(
        uniform vec3 colour; uniform float opacity;
        void main() {
            gl_FragColor = vec4(colour, opacity);
            #include <encodings_fragment>
        })";
    mesh = Mesh::create(geometry_, material_);
    mesh->frustumCulled = false;
}

void Ribbons::set(const float* values, int segments) {
    segments = std::min(segments, capacity_);
    const auto from = geometry_->getAttribute<float>("from");
    const auto to = geometry_->getAttribute<float>("to");
    for (int i = 0; i < segments; i++, values += 6) {
        from->setXYZ(i, values[0], values[1], values[2]);
        to->setXYZ(i, values[3], values[4], values[5]);
    }
    from->needsUpdate();
    to->needsUpdate();
    geometry_->instanceCount = segments;
}

void Ribbons::fit(float width, float height, float thickness) {
    material_->uniforms["size"].setValue(Vector2(width, height));
    material_->uniforms["width"].setValue(width_ * thickness);
}

/// A limb of fixed length that can be moved, for the arm that hits the puck.
struct Room::Limb {
    std::shared_ptr<Group> group = Group::create();

    Limb(const std::shared_ptr<Material>& material, float length, float r1, float r2, Object3D& parent) {
        solid(upright(CylinderGeometry::create(r2, r1, length, 24)), material, {0, 0, length / 2}, *group);
        solid(SphereGeometry::create(r1, 24, 16), material, {0, 0, 0}, *group);
        solid(SphereGeometry::create(r2, 24, 16), material, {0, 0, length}, *group);
        parent.add(group);
    }

    void move(const Vector3& from, const Vector3& to) const {
        group->position.copy(from);
        group->quaternion.setFromUnitVectors(Vector3(0, 0, 1), (to - from).normalize());
    }
};

/// The arm of the 2015 paper, with a mallet. Its joints lie in one horizontal plane.
struct Room::PlayingArm {
    std::shared_ptr<Group> group = Group::create();
    std::shared_ptr<Material> skin = matt(0xc68e6c, 0.6f);
    std::shared_ptr<Material> shirt = matt(0x7d2f3c, 0.85f);
    float height;
    Limb upper, fore;
    std::shared_ptr<Mesh> fist, held;
    std::array<std::shared_ptr<Mesh>, 4> fingers;

    PlayingArm(const ArmSize& size, float scale)
        : height(size.height),
          upper(shirt, size.upper, 0.056f, 0.044f, *group),
          fore(skin, size.fore - 0.07f, 0.041f, 0.027f, *group),
          fist(solid(SphereGeometry::create(0.044f, 24, 16), skin, {}, *group)),
          held(mallet(0x1c6fd1, {}, *group)) {
        fist->scale.set(0.95f, 1, 0.75f);
        for (auto& finger : fingers) finger = solid(CapsuleGeometry::create(0.0095f, 0.03f, 6, 12), skin, {}, *group);
        held->scale.set(scale, scale, 1);
    }

    void pose(const Vector3& shoulder, const Vector3& elbow, const Vector3& hand) const {
        upper.move(shoulder, elbow);
        fore.move(elbow, hand);
        const float along = std::atan2(hand.y - elbow.y, hand.x - elbow.x);
        const float c = std::cos(along), s = std::sin(along);
        const auto near = [&](float ahead, float side, float up) {
            return Vector3(hand.x + ahead * c - side * s, hand.y + ahead * s + side * c, hand.z + up);
        };
        fist->position.copy(near(-0.022f, 0, 0.004f));
        fist->rotation.z = along;
        for (int i = 0; i < 4; i++) {
            const float side = static_cast<float>(i) - 1.5f;
            fingers[i]->position.copy(near(0.016f - 0.004f * std::abs(side), side * 0.017f, -0.008f));
            fingers[i]->rotation.set(pi / 2, 0, 0);
        }
        held->position.set(hand.x, hand.y, hand.z - height + 0.001f);
    }
};

/// The arm that catches the ball. Its hand is open and has no joint at the wrist in
/// the model, so the way it is turned here is only for the picture.
struct Room::CatchingArm {
    std::shared_ptr<Group> group = Group::create();
    std::shared_ptr<Material> skin = matt(0xc68e6c, 0.6f);
    std::shared_ptr<Material> shirt = matt(0x7d2f3c, 0.85f);
    float foreLength;
    Limb upper, fore;
    std::shared_ptr<Group> hand_ = Group::create();// x across the palm, y towards the fingertips, z out of the palm
    struct Finger {
        std::shared_ptr<Group> root = Group::create(), middle = Group::create();
    };
    std::array<Finger, 5> fingers;

    explicit CatchingArm(const ArmSize& size)
        : foreLength(size.fore - 0.06f),
          upper(shirt, size.upper, 0.056f, 0.044f, *group),
          fore(skin, foreLength, 0.041f, 0.027f, *group) {
        const auto palm = solid(SphereGeometry::create(1, 28, 20), skin, {0, -0.005f, 0.002f}, *hand_);
        palm->scale.set(0.043f, 0.052f, 0.019f);
        const std::array<float, 5> lengths{0.042f, 0.046f, 0.043f, 0.035f, 0.04f};
        for (int i = 0; i < 5; i++) {
            auto& [root, middle] = fingers[i];
            const float thick = i == 4 ? 0.0105f : 0.0088f, length = lengths[i];
            for (const auto& [part, share] : {std::pair{root, 1.f}, std::pair{middle, 0.8f}}) {
                solid(CapsuleGeometry::create(thick * (share < 1 ? 0.92f : 1), length * share, 6, 12), skin, {0, length * share / 2, 0}, *part);
            }
            middle->position.y = length;
            root->add(middle);
            if (i < 4) root->position.set(0.03f - 0.02f * static_cast<float>(i), 0.036f - 0.004f * std::abs(static_cast<float>(i) - 1.f), 0.002f);
            else root->position.set(0.034f, -0.022f, 0.004f);
            hand_->add(root);
        }
        group->add(hand_);
    }

    void pose(const Vector3& shoulder, const Vector3& elbow, const Vector3& hand, const Vector3& facing, float grip) const {
        const Vector3 out = facing.clone().normalize();
        const auto across = [&](const Vector3& v) { return v - out * v.dot(out); };
        // The fingers go on from the forearm as far as the palm allows, and otherwise point up.
        const Vector3 ahead = (across((hand - elbow).normalize()) + across({0, 0, 1}) * 0.6f).normalize();
        const Vector3 side = Vector3().crossVectors(ahead, out);
        hand_->quaternion.setFromRotationMatrix(Matrix4().makeBasis(side, ahead, out));
        hand_->position.copy(hand);
        const Vector3 wrist = hand - ahead * 0.052f - out * 0.004f;
        upper.move(shoulder, elbow);
        fore.move(elbow, wrist);
        fore.group->scale.z = (wrist - elbow).length() / foreLength;
        for (int i = 0; i < 5; i++) {
            const float spread = i < 4 ? 0.13f * (static_cast<float>(i) - 1.5f) * (1 - 0.6f * grip) : -0.95f;
            const float curl = (i < 4 ? 0.12f : 0.25f) + (i < 4 ? 0.62f : 0.45f) * grip;
            fingers[i].root->rotation.set(curl, 0, spread, Euler::RotationOrders::ZXY);
            fingers[i].middle->rotation.x = 0.15f + 0.75f * grip;
        }
    }
};

/// The table. Its group's origin is the middle of the playing surface.
std::shared_ptr<Group> Room::table(const TableSize& size, bool withMallets) {
    const auto [scale, hw, hl, height] = size;
    const float goal = 0.15f * scale;// half its width
    auto group = Group::create();
    rim_ = Group::create();
    group->add(rim_);
    const auto cabinet = MeshPhysicalMaterial::create(Physical().color(0x23262c).roughness(0.4f).metalness(0).clearcoat(0.7f).clearcoatRoughness(0.2f));
    const auto rail = MeshPhysicalMaterial::create(Physical().color(0x17191d).roughness(0.45f).metalness(0).clearcoat(0.4f));
    const auto metal = matt(0xc9ced6, 0.28f, 1);
    const auto field = MeshPhysicalMaterial::create(Physical().map(field_).roughness(0.5f).metalness(0).clearcoat(0.35f).clearcoatRoughness(0.15f));
    solid(PlaneGeometry::create(2 * hw, 2 * hl), field, {0, 0, 0}, *group, false);
    const float wide = 0.09f;
    solid(roundedBox(2 * (hw + wide), 2 * (hl + wide), 0.2f, 0.05f), cabinet, {0, 0, -0.205f}, *group);
    for (const float side : {-1.f, 1.f}) {
        solid(roundedBox(wide, 2 * (hl + wide), 0.05f, 0.02f), rail, {side * (hw + wide / 2), 0, -0.01f}, *rim_);
        const float end = side * (hl + wide / 2);
        for (const float half : {-1.f, 1.f}) {
            solid(roundedBox(hw - goal, wide, 0.05f, 0.015f), rail, {half * (hw + goal) / 2, end, -0.01f}, *rim_);
        }
        solid(BoxGeometry::create(2 * goal, 0.004f, 0.012f), metal, {0, side * hl, 0.034f}, *rim_);
        solid(BoxGeometry::create(2 * goal, wide, 0.014f), rail, {0, end, 0.033f}, *rim_);
        solid(BoxGeometry::create(2 * goal, 0.05f, 0.03f), plain(0x050608, true), {0, side * (hl + 0.03f), 0.011f}, *rim_);
        for (const float x : {-1.f, 1.f}) {
            const auto leg = solid(roundedBox(0.1f, 0.1f, height - 0.2f, 0.02f), cabinet, {x * (hw - 0.03f), side * (hl - 0.12f), -height + 0.02f}, *group);
            leg->scale.z = 0.99f;
            solid(upright(CylinderGeometry::create(0.045f, 0.055f, 0.03f, 24)), metal, {x * (hw - 0.03f), side * (hl - 0.12f), -height + 0.015f}, *group);
        }
        if (!withMallets) continue;
        const auto handle = mallet(side < 0 ? 0x1c6fd1 : 0x1d9a63, {0, side * 0.93f * scale, 0.001f}, *group);
        handle->scale.set(scale, scale, scale);
    }
    return group;
}

/// The observer, with the egocentre at the origin. Low eyes mean bent knees. A
/// player sits on a stool. A player's right arm is a PlayingArm or a CatchingArm.
std::shared_ptr<Group> Room::observer(float floor, Scenery scenery) const {
    const bool playing = scenery == Playing, catching = scenery == Catching;
    auto group = Group::create();
    const auto skin = matt(0xc68e6c, 0.6f);
    const auto hair = matt(0x33261f, 0.9f);
    const auto shirt = matt(0x7d2f3c, 0.85f);
    const auto trousers = matt(0x262d3a, 0.9f);
    const auto shoes = matt(0xd7d4cc, 0.7f);
    const float back = -0.085f;// the middle of the head lies behind the eyes

    solid(SphereGeometry::create(0.095f, 40, 28), skin, {0, back, 0.01f}, *group)->scale.set(0.82f, 1, 1.22f);
    const auto cap = SphereGeometry::create(0.1f, 40, 20, 0, 2 * pi, 0, 1.75f);
    cap->rotateX(pi / 2 + 0.35f);
    solid(cap, hair, {0, back - 0.014f, 0.022f}, *group)->scale.set(0.86f, 1, 1.2f);
    for (const float side : {-1.f, 1.f}) {
        solid(SphereGeometry::create(0.013f, 16, 12), matt(0xf5f3ef, 0.2f), {side * 0.031f, -0.004f, 0}, *group);
        solid(SphereGeometry::create(0.007f, 12, 10), hair, {side * 0.031f, 0.005f, -0.003f}, *group);
        solid(SphereGeometry::create(0.018f, 16, 12), skin, {side * 0.079f, back, -0.01f}, *group)->scale.set(0.5f, 1, 1.6f);
    }
    limb(skin, {0, 0, -0.028f}, {0, 0.017f, -0.045f}, 0.008f, 0.011f, *group);
    limb(skin, {0, back - 0.02f, -0.08f}, {0, back - 0.03f, -0.19f}, 0.05f, 0.055f, *group);

    const float chest = back - 0.035f;
    auto smooth = SplineCurve({{0.f, 0.f}, {0.15, 0.01}, {0.165, 0.08}, {0.15, 0.2}, {0.17, 0.34}, {0.185, 0.44}, {0.15, 0.51}, {0.06, 0.55}, {0.f, 0.555f}}).getPoints(40);
    for (auto& p : smooth) p.x = std::max(0.f, p.x);
    const auto torso = solid(upright(LatheGeometry::create(smooth, 48)), shirt, {0, chest, playing ? -0.7f : -0.72f}, *group);
    torso->scale.set(1.08f, 0.66f, 1);
    if (playing || catching) torso->rotation.x = -0.12f;

    if (playing) {
        const auto wood = matt(0x8a6238, 0.6f);
        const float seat = -0.78f;
        solid(upright(CylinderGeometry::create(0.19f, 0.19f, 0.035f, 40)), wood, {0, chest, seat}, *group);
        for (int i = 0; i < 4; i++) {
            const float c = std::cos(pi / 4 + static_cast<float>(i) * pi / 2), s = std::sin(pi / 4 + static_cast<float>(i) * pi / 2);
            limb(wood, {0.12f * c, chest + 0.12f * s, seat}, {0.17f * c, chest + 0.17f * s, floor}, 0.014f, 0.012f, *group);
        }
        for (const float side : {-1.f, 1.f}) {
            const Vector3 knee(side * 0.14f, chest + 0.4f, -0.66f);
            limb(trousers, {side * 0.095f, chest, -0.69f}, knee, 0.088f, 0.062f, *group);
            limb(trousers, knee, {side * 0.14f, chest + 0.42f, floor + 0.08f}, 0.062f, 0.046f, *group);
            solid(roundedBox(0.09f, 0.26f, 0.075f, 0.04f), shoes, {side * 0.14f, chest + 0.475f, floor}, *group);
        }
        limb(shirt, {-0.19f, chest + 0.05f, -0.22f}, {-0.25f, chest, -0.47f}, 0.055f, 0.045f, *group);
        limb(skin, {-0.25f, chest, -0.47f}, {-0.16f, chest + 0.2f, -0.585f}, 0.04f, 0.03f, *group);
        solid(SphereGeometry::create(0.042f, 20, 14), skin, {-0.15f, chest + 0.235f, -0.585f}, *group)->scale.set(0.9f, 1.2f, 0.5f);
        onLayer(*group, observerLayer);
        return group;
    }

    const float hip = std::max(-0.74f, floor + 0.12f);
    const float thigh = 0.42f, shin = 0.42f;
    const float ankle = floor + 0.08f;
    const float reach = std::min(hip - ankle, thigh + shin - 0.001f);
    const float bend = 0.35f * std::sqrt(thigh * thigh - reach * reach / 4) + 0.01f;
    for (const float side : {-1.f, 1.f}) {
        const float x = side * 0.095f;
        const Vector3 knee(x + side * 0.02f, chest + bend, hip - reach / 2);
        limb(trousers, {x, chest, hip}, knee, 0.088f, 0.062f, *group);
        limb(trousers, knee, {x + side * 0.02f, chest, ankle}, 0.062f, 0.046f, *group);
        solid(roundedBox(0.09f, 0.26f, 0.075f, 0.04f), shoes, {x + side * 0.02f, chest + 0.055f, floor}, *group);
        if (catching && side > 0) continue;
        const Vector3 elbow(side * 0.25f, chest - 0.03f, -0.5f);
        const Vector3 wrist(side * 0.24f, chest + 0.09f, -0.7f);
        limb(shirt, {side * 0.19f, chest, -0.24f}, elbow, 0.055f, 0.045f, *group);
        limb(skin, elbow, wrist, 0.04f, 0.03f, *group);
        solid(SphereGeometry::create(0.042f, 20, 14), skin, {wrist.x, wrist.y + 0.03f, wrist.z - 0.045f}, *group)->scale.set(0.6f, 0.9f, 1.25f);
    }
    onLayer(*group, observerLayer);
    return group;
}

/// The room around the table, with the origin on the floor below its middle.
std::shared_ptr<Group> Room::walls(const std::shared_ptr<Texture>& boards) const {
    auto group = Group::create();
    solid(PlaneGeometry::create(9, 9),
          MeshPhysicalMaterial::create(Physical().map(boards).roughness(0.5f).metalness(0).clearcoat(0.25f).clearcoatRoughness(0.4f)),
          {0, 0, 0}, *group, false);
    const auto paint = matt(0x5d7078, 0.95f);
    const auto skirting = matt(0xd8d3c8, 0.7f);
    // One-sided walls: from outside, the camera looks through them.
    for (int i = 0; i < 4; i++) {
        auto side = Group::create();
        side->rotation.z = static_cast<float>(i) * pi / 2;
        solid(upright(PlaneGeometry::create(9, 3.2f)), paint, {0, 4.5f, 1.6f}, *side, false);
        solid(upright(PlaneGeometry::create(9, 0.12f)), skirting, {0, 4.49f, 0.06f}, *side, false);
        group->add(side);
    }
    const auto frame = [&](float x, int colour) {
        solid(BoxGeometry::create(0.78f, 0.03f, 1.03f), matt(0x1b1c1f, 0.5f), {x, 4.47f, 1.65f}, *group, false);
        solid(BoxGeometry::create(0.7f, 0.034f, 0.95f), matt(colour, 0.9f), {x, 4.468f, 1.65f}, *group, false);
    };
    frame(-1.5f, 0xc9a15a);
    frame(-0.5f, 0xa9b9bd);
    frame(0.5f, 0xb5543f);
    return group;
}

/// A lawn for long throws, with a line across it every 5 m from the observer.
std::shared_ptr<Group> Room::field() const {
    auto group = Group::create();
    solid(CircleGeometry::create(450, 96), matt(0x4c6b3c, 1), {0, 0, 0}, *group, false);
    for (int i = 1; i <= 8; i++) {
        solid(PlaneGeometry::create(6, 0.08f), matt(0xd5dccb, 1), {0, 5.f * static_cast<float>(i), 0.01f}, *group, false);
    }
    group->visible = false;
    return group;
}

void Room::goOutside(float enlarged) {
    enlarged_ = enlarged;
    const bool out = enlarged > 1;
    walls_->visible = lamp_->visible = !out;
    outside_->visible = ballShade_->visible = out;
    scene_->background = Color(out ? 0x3f5a78 : 0x20242b);
}

Room::Room(GLRenderer& renderer, Picture floor, Picture field)
    : renderer_(renderer), field_(texture(std::move(field), 1)) {
    renderer.shadowMap().enabled = true;
    renderer.shadowMap().autoUpdate = false;// once for both views, in movePuck()
    renderer.shadowMap().type = ShadowMap::PFC;
    renderer.toneMapping = ToneMapping::ACESFilmic;
    renderer.toneMappingExposure = 1.05f;
    renderer.setScissorTest(true);

    scene_->background = Color(0x20242b);
    scene_->environment = surroundings(renderer);

    lamp_ = SpotLight::create(0xffe8cc, 30.f, 9, 0.95f, 0.6f, 2);
    lamp_->position.set(0, 0, 2.5f);
    lamp_->castShadow = true;
    lamp_->shadow->mapSize.set(2048, 2048);
    lamp_->shadow->bias = -0.0004f;
    lamp_->shadow->normalBias = 0.01f;
    lamp_->shadow->radius = 5;
    if (auto* camera = lamp_->shadow->camera->as<PerspectiveCamera>()) camera->nearPlane = 0.5f;
    const auto daylight = DirectionalLight::create(0xbcd4ff, 1.1f);
    daylight->position.set(-4, 1.5f, 2.5f);
    const auto fill = HemisphereLight::create(0xdfe8f5, 0x6a5747, 1.3f);
    const auto middle = Object3D::create();
    lamp_->setTarget(*middle);
    daylight->setTarget(*middle);
    walls_ = walls(texture(std::move(floor), 5));
    place_->add(middle);
    place_->add(walls_);
    outside_ = this->field();
    scene_->add(outside_);
    for (const std::shared_ptr<Object3D>& light : std::initializer_list<std::shared_ptr<Object3D>>{lamp_, daylight, fill}) {
        light->layers.enable(observerLayer);
        place_->add(light);
    }
    scene_->add(place_);

    const std::vector<Vector2> profile{{0.0, 0.0}, {0.038, 0.0}, {0.04, 0.002}, {0.04, 0.008}, {0.037, 0.0105}, {0.029, 0.0105}, {0.028, 0.009}, {0.0, 0.009}};
    puck_ = solid(upright(LatheGeometry::create(profile, 56)),
                  MeshPhysicalMaterial::create(Physical().color(0xb00418).roughness(0.35f).metalness(0).clearcoat(0.5f)), {}, *scene_);

    ball_ = solid(SphereGeometry::create(1, 40, 28), matt(0xcfe23a, 0.85f), {}, *scene_);
    ball_->visible = false;
    const auto shade = plain(0x0c140a);
    shade->transparent = true;
    shade->opacity = 0.6f;
    ballShade_ = Mesh::create(CircleGeometry::create(1, 24), shade);
    ballShade_->visible = false;
    scene_->add(ballShade_);

    lines_[Thin] = std::make_unique<Ribbons>(36 * 60, 0xd6f1ff, 0.7f, 0.55f);
    lines_[Thick] = std::make_unique<Ribbons>(4 * 60, 0xffffff, 1.4f, 0.95f);
    lines_[Gaze] = std::make_unique<Ribbons>(1, 0xffffff, 1.f, 0.5f);
    lines_[Real] = std::make_unique<Ribbons>(64, 0xff4d63, 1.8f, 1.f);
    lines_[Steady] = std::make_unique<Ribbons>(64, 0xffc83d, 2.2f, 1.f);
    lines_[Reach] = std::make_unique<Ribbons>(128, 0x7dffb0, 2.4f, 1.f);
    for (const auto& line : lines_) scene_->add(line->mesh);
    lines_[Gaze]->mesh->layers.set(observerLayer);

    for (int i = 0; i < BeadsCount; i++) {
        beads_[i] = InstancedMesh::create(SphereGeometry::create(0.011f, 14, 10), plain(i == RealBeads ? 0xff4d63 : 0xffc83d), 120);
        beads_[i]->frustumCulled = false;
        scene_->add(beads_[i]);
    }
    // On the light curves, at equal steps in time. The same dots are in both views and in Figure 6 or 7.
    fanDots_ = InstancedMesh::create(SphereGeometry::create(1, 10, 8), plain(0xffffff), fanDotCapacity);
    fanDots_->frustumCulled = false;
    scene_->add(fanDots_);
    spot_ = Mesh::create(TorusGeometry::create(1, 0.09f, 10, 48), plain(0xffc83d));
    scene_->add(spot_);

    // Drawn on top of everything, because they often point down through the table.
    // Seen from the eyes, they would hide the paths behind them.
    for (int i = 0; i < ArrowCount; i++) {
        const auto colour = plain(i == Seeming ? 0x5ee0a0 : 0x6db4ff);
        colour->depthTest = false;
        colour->transparent = true;
        auto& [group, shaft, head] = arrows_[i];
        group = Group::create();
        shaft = Mesh::create(CylinderGeometry::create(0.008f, 0.008f, 1, 12), colour);
        shaft->geometry()->translate(0, 0.5f, 0);
        head = Mesh::create(ConeGeometry::create(0.028f, 0.075f, 20), colour);
        head->geometry()->translate(0, -0.0375f, 0);
        shaft->renderOrder = head->renderOrder = 2;
        group->add(shaft);
        group->add(head);
        onLayer(*group, observerLayer);
        scene_->add(group);
    }

    cameras_[Outside] = PerspectiveCamera::create(32, 1, 0.1f, 600);
    cameras_[Outside]->layers.enable(observerLayer);
    cameras_[Eye] = PerspectiveCamera::create(58, 1, 0.03f, 600);
    for (const auto& camera : cameras_) camera->up.set(0, 0, 1);
}

void Room::arrange(float eyeHeight, const TableSize& size, const Vector3& centre, Scenery scenery, const ArmSize& arm) {
    place_->position.copy(centre);
    walls_->position.z = -size.height;
    outside_->position.z = -size.height - eyeHeight;
    if (scenery != Throwing) goOutside(1);
    if (!person_ || scale_ != size.scale || scenery_ != scenery) {
        discard(furniture_);
        discard(machine_);
        if (arm_) discard(arm_->group);
        if (catcher_) discard(catcher_->group);
        const bool inAir = scenery == Throwing || scenery == Catching;
        furniture_ = machine_ = nullptr;
        scale_ = size.scale;
        scenery_ = scenery;
        if (!inAir) {
            furniture_ = table(size, scenery == Watching);
            place_->add(furniture_);
        }
        puck_->scale.set(scale_, scale_, std::sqrt(scale_));
        puck_->visible = !inAir;
        ball_->visible = inAir;
        // High enough for the ball to pass below it
        lamp_->position.z = inAir ? 3.4f : 2.5f;
        lamp_->intensity = inAir ? 55.f : 30.f;
        arm_ = scenery == Playing ? std::make_shared<PlayingArm>(arm, scale_) : nullptr;
        if (arm_) scene_->add(arm_->group);
        catcher_ = scenery == Catching ? std::make_shared<CatchingArm>(arm) : nullptr;
        if (catcher_) scene_->add(catcher_->group);
    }
    discard(person_);
    person_ = observer(-(size.height + eyeHeight), scenery);
    scene_->add(person_);
    // Eyes level with the table would see only its raised rim, so leave that out.
    if (furniture_) onLayer(*rim_, eyeHeight < 0.1f ? observerLayer : 0);
}

/// A tube on three legs. The ball leaves it at the open end.
void Room::placeMachine(const Vector3& mouth, const Vector3& direction, float ballRadius) {
    discard(machine_);
    ballRadius_ = ballRadius;
    ball_->scale.set(ballRadius, ballRadius, ballRadius);
    goOutside(mouth.y > 7 ? mouth.y / 6 : 1);
    machine_ = Group::create();
    const auto dark = matt(0x23262c, 0.45f);
    const auto metal = matt(0xc9ced6, 0.3f, 1);
    const Vector3 along = direction.clone().normalize();
    const float wide = ballRadius + 0.02f;
    const auto tube = solid(CylinderGeometry::create(wide, wide, 0.5f, 32, 1, true), dark, mouth - along * 0.25f, *machine_);
    tube->material()->side = Side::Double;
    tube->quaternion.setFromUnitVectors(Vector3(0, 1, 0), along);
    const auto rim = solid(TorusGeometry::create(wide, 0.012f, 10, 40), metal, mouth, *machine_);
    rim->quaternion.setFromUnitVectors(Vector3(0, 0, 1), along);
    const Vector3 back = mouth - along * 0.42f;
    const auto body = solid(roundedBox(2 * wide + 0.12f, 0.24f, 2 * wide + 0.1f, 0.03f), matt(0xb5543f, 0.5f), back - Vector3(0, 0, wide + 0.05f), *machine_);
    body->receiveShadow = true;
    const float floor = place_->position.z + walls_->position.z;
    for (int i = 0; i < 3; i++) {
        const float a = pi / 2 + static_cast<float>(i) * 2 * pi / 3;
        limb(metal, back - Vector3(0, 0, wide), {back.x + 0.32f * std::cos(a), back.y + 0.32f * std::sin(a), floor}, 0.016f, 0.012f, *machine_);
    }
    scene_->add(machine_);
}

void Room::movePuck(const Vector3& at) {
    puck_->position.copy(at);
    ball_->position.copy(at);
    ballShade_->position.set(at.x, at.y, outside_->position.z + 0.02f);
    renderer_.shadowMap().needsUpdate = true;
}

void Room::setBeads(Beads beads, const float* values, int count) {
    count = std::min(count, 120);
    Matrix4 matrix;
    for (int i = 0; i < count; i++, values += 3) {
        const Vector3 at(values[0], values[1], values[2]);
        const float larger = std::min(enlarged_, 1 + at.length());// not in the way close to the eyes
        beads_[beads]->setMatrixAt(i, matrix.makeScale(larger, larger, larger).setPosition(at));
    }
    beads_[beads]->setCount(count);
    beads_[beads]->visible = count > 0;
    beads_[beads]->instanceMatrix()->needsUpdate();
}

/// Dots that all look equally large from the eyes. The four thick lines have
/// larger ones, in a colour each.
void Room::setFanDots(const float* values, int count) {
    static const std::array<Color, 4> fourLines{0x4fd8ff, 0xffffff, 0xff7ad9, 0xb58cff};
    count = std::min(count, fanDotCapacity);
    Matrix4 matrix;
    for (int i = 0; i < count; i++, values += 4) {
        const Vector3 at(values[0], values[1], values[2]);
        const int curve = static_cast<int>(values[3]);
        const bool thick = curve % 9 == 0;
        const float radius = (thick ? 0.0095f : 0.003f) * at.length();
        fanDots_->setColorAt(i, thick ? fourLines[curve / 9] : Color(0xffffff));
        fanDots_->setMatrixAt(i, matrix.makeScale(radius, radius, radius).setPosition(at));
    }
    fanDots_->setCount(count);
    fanDots_->visible = count > 0;
    fanDots_->instanceMatrix()->needsUpdate();
    if (fanDots_->instanceColor()) fanDots_->instanceColor()->needsUpdate();
}

void Room::poseArm(const Vector3& shoulder, const Vector3& elbow, const Vector3& hand) {
    if (arm_) arm_->pose(shoulder, elbow, hand);
}

void Room::poseCatch(const Vector3& shoulder, const Vector3& elbow, const Vector3& hand, const Vector3& facing, float grip) {
    if (catcher_) catcher_->pose(shoulder, elbow, hand, facing, grip);
}

void Room::markSpot(const std::optional<Vector3>& at, float radius, const Vector3& facing) {
    spot_->visible = at.has_value();
    if (!at) return;
    spot_->position.copy(*at);
    spot_->scale.set(radius, radius, radius);
    spot_->quaternion.setFromUnitVectors(Vector3(0, 0, 1), facing.clone().normalize());
}

void Room::setArrow(Arrow which, const std::optional<Vector3>& arrow) {
    const auto& [group, shaft, head] = arrows_[which];
    group->visible = arrow.has_value();
    if (!arrow) return;
    const float length = arrow->length();
    group->position.copy(puck_->position);
    group->quaternion.setFromUnitVectors(Vector3(0, 1, 0), arrow->clone().normalize());
    group->scale.set(enlarged_, enlarged_, enlarged_);
    shaft->scale.y = std::max(0.001f, length / enlarged_ - 0.07f);
    head->position.y = length / enlarged_;
}

void Room::aim(View view, const Vector3& from, const Vector3& to) {
    cameras_[view]->position.copy(from);
    cameras_[view]->lookAt(to);
}

void Room::draw(View view, int width, int height, float thickness, int left) {
    renderer_.setViewport(left, 0, width, height);
    renderer_.setScissor(left, 0, width, height);
    for (const auto& line : lines_) line->fit(static_cast<float>(width), static_cast<float>(height), thickness);
    cameras_[view]->aspect = static_cast<float>(width) / static_cast<float>(height);
    cameras_[view]->updateProjectionMatrix();
    // From far away, the ball would be too small to see. The observer sees it as it is.
    float radius = ballRadius_;
    if (view == Outside && enlarged_ > 1) {
        const float pixel = 2 * std::tan(math::degToRad(cameras_[view]->fov / 2)) * cameras_[view]->position.distanceTo(ball_->position) / static_cast<float>(height);
        radius = std::max(radius, 3.5f * thickness * pixel);
    }
    ball_->scale.set(radius, radius, radius);
    ballShade_->scale.set(radius, radius, 1);
    renderer_.render(*scene_, *cameras_[view]);
}

Vector2 Room::onScreen(const Vector3& point) const {
    Vector3 p = point;
    p.project(*cameras_[Outside]);
    return {p.x, p.y};
}

std::optional<Vector3> Room::onTable(const Vector2& place) const {
    Raycaster ray;
    ray.setFromCamera(place, *cameras_[Outside]);
    const float t = (place_->position.z - ray.ray.origin.z) / ray.ray.direction.z;
    if (t <= 0) return std::nullopt;
    return ray.ray.origin + ray.ray.direction * t;
}
