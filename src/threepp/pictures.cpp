#include "pictures.hpp"

#include <algorithm>
#include <cmath>

namespace {

    using Colour = std::array<float, 3>;// red, green and blue, from 0 to 1

    class Drawing {
    public:
        Drawing(int width, int height) : width_(width), height_(height), pixels_(width * height) {}

        /// Paints over a pixel. `cover` is from 0 (nothing) to 1 (all of it).
        void paint(int x, int y, const Colour& colour, float cover) {
            if (x < 0 || y < 0 || x >= width_ || y >= height_ || cover <= 0) return;
            auto& pixel = pixels_[y * width_ + x];
            for (int i = 0; i < 3; i++) pixel[i] += (colour[i] - pixel[i]) * std::min(cover, 1.f);
        }

        /// A rectangle with smooth edges.
        void fill(float x, float y, float w, float h, const Colour& colour, float opacity = 1) {
            const auto cover = [](int at, float from, float length) {
                return std::min(at + 1.f, from + length) - std::max(static_cast<float>(at), from);
            };
            for (int j = std::max(0, static_cast<int>(std::floor(y))); static_cast<float>(j) < std::min(y + h, static_cast<float>(height_)); j++) {
                for (int i = std::max(0, static_cast<int>(std::floor(x))); static_cast<float>(i) < std::min(x + w, static_cast<float>(width_)); i++) {
                    paint(i, j, colour, opacity * cover(i, x, w) * cover(j, y, h));
                }
            }
        }

        /// A ring, or a disc if it is as wide as its radius.
        void ring(float x, float y, float radius, float width, const Colour& colour) {
            const float outer = radius + width / 2 + 1;
            for (int j = static_cast<int>(y - outer); static_cast<float>(j) <= y + outer; j++) {
                for (int i = static_cast<int>(x - outer); static_cast<float>(i) <= x + outer; i++) {
                    const float away = std::hypot(static_cast<float>(i) + 0.5f - x, static_cast<float>(j) + 0.5f - y);
                    paint(i, j, colour, width / 2 - std::abs(away - radius) + 0.5f);
                }
            }
        }

        [[nodiscard]] Picture finish() const {
            Picture picture{{}, static_cast<unsigned int>(width_), static_cast<unsigned int>(height_)};
            picture.pixels.reserve(4 * pixels_.size());
            for (const auto& pixel : pixels_) {
                for (const float part : pixel) picture.pixels.push_back(static_cast<unsigned char>(std::lround(255 * std::clamp(part, 0.f, 1.f))));
                picture.pixels.push_back(255);
            }
            return picture;
        }

    private:
        int width_, height_;
        std::vector<Colour> pixels_;
    };

    Colour hex(int value) {
        return {static_cast<float>(value >> 16) / 255, static_cast<float>(value >> 8 & 255) / 255, static_cast<float>(value & 255) / 255};
    }

    /// Hue in degrees, saturation and lightness from 0 to 1.
    Colour hsl(float hue, float saturation, float lightness) {
        const auto part = [&](float n) {
            const float k = std::fmod(n + hue / 30, 12.f);
            return lightness - saturation * std::min(lightness, 1 - lightness) * std::max(-1.f, std::min({k - 3, 9 - k, 1.f}));
        };
        return {part(0), part(8), part(4)};
    }

}// namespace

Picture floorboards(int size) {
    Drawing drawing(size, size);
    long long seed = 7;// the same boards each time
    const auto random = [&] {
        seed = seed * 16807 % 2147483647;
        return static_cast<float>(static_cast<double>(seed) / 2147483647);
    };
    const Colour black{0, 0, 0};
    const auto whole = static_cast<float>(size);
    const float board = whole / 8;
    for (int i = 0; i < 8; i++) {
        const float x = static_cast<float>(i) * board;
        float y = -random() * whole / 2;
        while (y < whole) {
            const float length = whole * (0.35f + 0.3f * random());
            const float hue = 26 + 5 * random(), saturation = 0.34f + 0.08f * random(), lightness = 0.27f + 0.08f * random();
            drawing.fill(x, y, board, length, hsl(hue, saturation, lightness));
            for (int k = 0; k < 26; k++) {
                const float opacity = 0.05f + 0.08f * random(), across = random(), width = 1 + random();
                drawing.fill(x + across * board, y, width, length, hex(0x140a00), opacity);
            }
            drawing.fill(x, y, board, 2, black, 0.55f);
            y += length;
        }
        drawing.fill(x, 0, 2, whole, black, 0.55f);
    }
    return drawing.finish();
}

Picture playingField(int width) {
    Drawing drawing(width, 2 * width);
    const auto w = static_cast<float>(width);
    const float metre = w / 1.05f;// the markings grow with the table
    const Colour white = hex(0xdfe9f5);
    drawing.fill(0, 0, w, 2 * w, hex(0x17457f));
    for (int i = 1; i < 28; i++) {
        for (int j = 1; j < 56; j++) {
            drawing.ring(0.0375f * static_cast<float>(i) * metre, 0.0375f * static_cast<float>(j) * metre, 0.8f, 1.6f, hex(0x0c2c56));
        }
    }
    for (const float y : {0.f, 2 * w}) drawing.ring(w / 2, y, 0.26f * metre, 0.012f * metre, white);
    drawing.ring(w / 2, w, 0.16f * metre, 0.012f * metre, white);
    drawing.fill(0, w - 0.006f * metre, w, 0.012f * metre, hex(0xe8a3a0));
    return drawing.finish();
}
