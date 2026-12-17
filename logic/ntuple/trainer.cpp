// Afterstate TD(0) following Szubert & Jaskowski (2014). Inspired by moporgic/TDL2048.
#include <algorithm>
#include <array>
#include <charconv>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <string_view>
#include <vector>

using Board = std::array<uint8_t, 16>; // Entries are log2(tile), with 0 for empty.
using Pattern = std::array<uint8_t, 5>;
constexpr Pattern shapes[] = {{0,1,2,3,4}, {0,1,2,4,5}, {4,5,6,7,9}, {4,5,6,9,10}};
constexpr int width = 1 << 20;
constexpr int count = std::size(shapes) * 8;
using Features = std::array<int, count>;

struct Network {
    std::array<Pattern, count> patterns;
    std::vector<float> weights = std::vector<float>(std::size(shapes) * width);

    Network() {
        int i = 0;
        for (auto shape : shapes) {
            for (int flip = 0; flip < 2; ++flip) {
                for (int rotation = 0; rotation < 4; ++rotation) {
                    patterns[i++] = shape;
                    for (auto &p : shape) p = (p % 4) * 4 + 3 - p / 4;
                }
                for (auto &p : shape) p ^= 3;
            }
        }
    }

    float value(const Board &board, Features &indices) const {
        float sum = 0;
        for (int i = 0; i < count; ++i) {
            int index = i / 8;
            for (auto p : patterns[i])
                index = index * 16 + std::min<int>(board[p], 15);
            indices[i] = index;
            sum += weights[index];
        }
        return sum;
    }

    void update(const Features &indices, float error) {
        for (int i : indices) weights[i] += (0.1f / count) * error;
    }

    void save(const char *path) const {
        std::ofstream file(path, std::ios::binary);
        file.exceptions(std::ios::badbit | std::ios::failbit);
        file.write("NT4x5v1", 8);
        for (const auto &pattern : patterns)
            file.write(reinterpret_cast<const char *>(pattern.data()), pattern.size());
        file.write(reinterpret_cast<const char *>(weights.data()), weights.size() * sizeof(float));
        file.close();
    }
};

int slide(const Board &board, Board &after, int action) {
    int reward = 0;
    for (int line = 0; line < 4; ++line) {
        const int stride = action % 2 ? 1 : 4;
        const int step = action < 2 ? stride : -stride;
        int from = (action % 2 ? line * 4 : line) + (action < 2 ? 0 : 3 * stride);
        int to = from;
        uint8_t pending = 0;
        for (int j = 0; j < 4; ++j, from += step) {
            auto tile = board[from];
            if (!tile) continue;
            if (tile == pending) {
                after[to - step]++;
                reward += 1 << (tile + 1);
                pending = 0;
            } else {
                after[to] = pending = tile;
                to += step;
            }
        }
    }
    return reward;
}

void spawn(Board &board, std::mt19937 &rng) {
    int empty[16], n = 0;
    for (int i = 0; i < 16; ++i)
        if (!board[i]) empty[n++] = i;
    int pos = empty[std::uniform_int_distribution<int>(0, n - 1)(rng)];
    board[pos] = std::bernoulli_distribution(0.9)(rng) ? 1 : 2;
}

int play(Network &net, std::mt19937 &rng) {
    Board board{};
    spawn(board, rng);
    Features previous{};
    float previous_value = 0;
    int score = 0;
    for (int turn = 0; ; ++turn) {
        spawn(board, rng);
        Board best{};
        Features selected{};
        int reward = 0;
        float target = 0, value = 0;
        bool found = false;
        for (int action = 0; action < 4; ++action) {
            Board after{};
            int points = slide(board, after, action);
            if (after == board) continue;
            Features indices;
            float estimate = net.value(after, indices);
            if (!found || points + estimate > target) {
                found = true;
                target = points + estimate;
                best = after;
                selected = indices;
                reward = points;
                value = estimate;
            }
        }
        if (turn) net.update(previous, target - previous_value);
        if (!found) return score;
        previous = selected;
        previous_value = value;
        board = best;
        score += reward;
    }
}

bool parse_number(std::string_view text, uint32_t &value) {
    const char *end = text.data() + text.size();
    auto result = std::from_chars(text.data(), end, value);
    return result.ec == std::errc{} && result.ptr == end;
}

int main(int argc, char **argv) {
    uint32_t games, seed;
    if (argc != 4 || !parse_number(argv[1], games) || games == 0 || !parse_number(argv[2], seed)) {
        std::cerr << "Usage: trainer games seed output.bin\n";
        return 1;
    }
    std::mt19937 rng(seed);
    Network net;
    auto start = std::chrono::steady_clock::now();
    int64_t score = 0;
    int block = 0;
    for (int64_t i = 1; i <= games; ++i) {
        score += play(net, rng);
        ++block;
        if (i % 1000 == 0 || i == games) {
            std::chrono::duration<double> elapsed = std::chrono::steady_clock::now() - start;
            std::cout << i << " games, mean score " << double(score) / block
                      << ", elapsed seconds " << elapsed.count() << std::endl;
            score = block = 0;
        }
    }
    try {
        net.save(argv[3]);
    } catch (const std::ios_base::failure &) {
        std::cerr << "Cannot write weights to " << argv[3] << '\n';
        return 1;
    }
    return 0;
}
