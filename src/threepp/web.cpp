// What the web page calls. See docs/air-hockey/room.js, which makes the WebGL
// context before it calls create().
#include "room.hpp"

#include <emscripten.h>

using namespace threepp;

namespace {

    std::unique_ptr<GLRenderer> renderer;
    std::unique_ptr<Room> room;
    float buffer[36 * 60 * 6];// numbers on their way from or to the page

    Vector3 vector(const float* v) { return {v[0], v[1], v[2]}; }

    /// Takes over a picture that the page has put in memory.
    Picture picture(unsigned char* pixels, int width, int height) {
        Picture result{{pixels, pixels + 4 * width * height}, static_cast<unsigned int>(width), static_cast<unsigned int>(height)};
        std::free(pixels);
        return result;
    }

}// namespace

#define PAGE extern "C" EMSCRIPTEN_KEEPALIVE

PAGE float* numbers() { return buffer; }

PAGE void create(unsigned char* floor, int floorWidth, int floorHeight, unsigned char* field, int fieldWidth, int fieldHeight) {
    renderer = std::make_unique<GLRenderer>(std::pair{300, 150});
    room = std::make_unique<Room>(*renderer, picture(floor, floorWidth, floorHeight), picture(field, fieldWidth, fieldHeight));
}

PAGE void arrange(float eyeHeight, float scale, float halfWidth, float halfLength, float height,
                  float x, float y, float z, int scenery, float upper, float fore, float armHeight) {
    room->arrange(eyeHeight, {scale, halfWidth, halfLength, height}, {x, y, z}, static_cast<Room::Scenery>(scenery), {upper, fore, armHeight});
}

PAGE void machine(float x, float y, float z, float alongX, float alongY, float alongZ, float ballRadius) {
    room->placeMachine({x, y, z}, {alongX, alongY, alongZ}, ballRadius);
}

PAGE void movePuck(float x, float y, float z) { room->movePuck({x, y, z}); }

PAGE void line(int which, const float* values, int segments) { room->setLine(static_cast<Room::Line>(which), values, segments); }

PAGE void beads(int which, const float* values, int count) { room->setBeads(static_cast<Room::Beads>(which), values, count); }

PAGE void fanDots(const float* values, int count) { room->setFanDots(values, count); }

PAGE void poseArm(const float* joints) { room->poseArm(vector(joints), vector(joints + 3), vector(joints + 6)); }

/// The arm that catches: shoulder, elbow, hand, the way the palm faces, and the grip.
PAGE void poseCatch(const float* v) { room->poseCatch(vector(v), vector(v + 3), vector(v + 6), vector(v + 9), v[12]); }

PAGE void spot(bool shown, float x, float y, float z, float radius, float alongX, float alongY, float alongZ) {
    room->markSpot(shown ? std::optional(Vector3(x, y, z)) : std::nullopt, radius, {alongX, alongY, alongZ});
}

PAGE void arrow(int which, bool shown, float x, float y, float z) {
    room->setArrow(static_cast<Room::Arrow>(which), shown ? std::optional(Vector3(x, y, z)) : std::nullopt);
}

PAGE void aim(int view, float x, float y, float z, float toX, float toY, float toZ) {
    room->aim(static_cast<Room::View>(view), {x, y, z}, {toX, toY, toZ});
}

PAGE void resize(int width, int height) { renderer->setSize({width, height}); }

PAGE void draw(int view, int width, int height, float thickness) {
    room->draw(static_cast<Room::View>(view), width, height, thickness);
}

PAGE void onScreen(float* values) {
    const Vector2 place = room->onScreen(vector(values));
    values[0] = place.x;
    values[1] = place.y;
}

PAGE bool onTable(float* values) {
    const auto point = room->onTable({values[0], values[1]});
    if (point) std::copy_n(&point->x, 3, values);
    return point.has_value();
}
