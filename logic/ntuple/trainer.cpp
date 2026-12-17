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

template<int N> using Board = std::array<uint8_t, N * N>; // Entries are log2(tile), with 0 for empty.
using Pattern = std::array<uint8_t, 5>;
template<int N> constexpr std::array<Pattern, 4> shapes = {{
    {0,1,2,3,4}, {0,1,2,4,5}, {4,5,6,7,9}, {4,5,6,9,10}
}};
template<> constexpr std::array<Pattern, 4> shapes<3> = {{
    {0,1,2,3,4}, {0,1,2,3,6}, {0,1,2,4,7}, {0,1,3,4,8}
}};
template<> constexpr std::array<Pattern, 4> shapes<5> = {{
    {0,1,2,3,4}, {0,1,2,5,6}, {5,6,7,8,12}, {6,7,8,11,12}
}};
constexpr int width = 1 << 20;
constexpr int count = 4 * 8;
using Features = std::array<int, count>;

template<int N> struct Network {
    std::array<Pattern, count> patterns;
    std::vector<float> weights = std::vector<float>(shapes<N>.size() * width);

    Network() {
        int i = 0;
        for (auto shape : shapes<N>) {
            for (int flip = 0; flip < 2; ++flip) {
                for (int rotation = 0; rotation < 4; ++rotation) {
                    patterns[i++] = shape;
                    for (auto &p : shape) p = (p % N) * N + N - 1 - p / N;
                }
                for (auto &p : shape) p = p / N * N + N - 1 - p % N;
            }
        }
    }

    float value(const Board<N> &board, Features &indices) const {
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
        char header[] = "NT4x5v1";
        header[2] = '0' + N;
        file.write(header, 8);
        for (const auto &pattern : patterns)
            file.write(reinterpret_cast<const char *>(pattern.data()), pattern.size());
        file.write(reinterpret_cast<const char *>(weights.data()), weights.size() * sizeof(float));
        file.close();
    }
};

template<int N>
int slide(const Board<N> &board, Board<N> &after, int action) {
    int reward = 0;
    for (int line = 0; line < N; ++line) {
        const int stride = action % 2 ? 1 : N;
        const int step = action < 2 ? stride : -stride;
        int from = (action % 2 ? line * N : line) + (action < 2 ? 0 : (N - 1) * stride);
        int to = from;
        uint8_t pending = 0;
        for (int j = 0; j < N; ++j, from += step) {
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

template<int N>
void spawn(Board<N> &board, std::mt19937 &rng) {
    int empty[N * N], n = 0;
    for (int i = 0; i < N * N; ++i)
        if (!board[i]) empty[n++] = i;
    int pos = empty[std::uniform_int_distribution<int>(0, n - 1)(rng)];
    board[pos] = std::bernoulli_distribution(0.9)(rng) ? 1 : 2;
}

template<int N>
int play(Network<N> &net, std::mt19937 &rng) {
    Board<N> board{};
    spawn<N>(board, rng);
    Features previous{};
    float previous_value = 0;
    int score = 0;
    for (int turn = 0; ; ++turn) {
        spawn<N>(board, rng);
        Board<N> best{};
        Features selected{};
        int reward = 0;
        float target = 0, value = 0;
        bool found = false;
        for (int action = 0; action < 4; ++action) {
            Board<N> after{};
            int points = slide<N>(board, after, action);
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

template<int N>
int train(uint32_t games, uint32_t seed, const char *path) {
    std::mt19937 rng(seed);
    Network<N> net;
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
        net.save(path);
    } catch (const std::ios_base::failure &) {
        std::cerr << "Cannot write weights to " << path << '\n';
        return 1;
    }
    return 0;
}

int main(int argc, char **argv) {
    uint32_t games, seed, size = 4;
    if ((argc != 4 && argc != 5) || !parse_number(argv[1], games) || games == 0 ||
        !parse_number(argv[2], seed) || (argc == 5 && !parse_number(argv[4], size)) ||
        size < 3 || size > 5) {
        std::cerr << "Usage: trainer games seed output.bin [3|4|5]\n";
        return 1;
    }
    if (size == 3) return train<3>(games, seed, argv[3]);
    if (size == 5) return train<5>(games, seed, argv[3]);
    return train<4>(games, seed, argv[3]);
}
