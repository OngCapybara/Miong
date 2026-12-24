#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <filesystem>
#include <algorithm>
#include <cctype>

namespace fs = std::filesystem;

std::string to_lower(std::string s) {
    std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c){ return std::tolower(c); });
    return s;
}

std::vector<std::string> tokenize(const std::string& text) {
    std::vector<std::string> tokens;
    std::string cur;
    for (char c : to_lower(text)) {
        if (std::isalnum(static_cast<unsigned char>(c))) cur += c;
        else if (!cur.empty()) { tokens.push_back(cur); cur.clear(); }
    }
    if (!cur.empty()) tokens.push_back(cur);
    return tokens;
}

int main(int argc, char* argv[]) {
    if (argc < 3) return 1;
    std::string folder = argv[1];
    auto q_tokens = tokenize(argv[2]);

    struct Chunk { int score; std::string text; };
    std::vector<Chunk> chunks;

    for (const auto& entry : fs::directory_iterator(folder)) {
        if (entry.path().extension() != ".md") continue;
        std::ifstream file(entry.path());
        std::string line, current, fname = entry.path().filename().string();
        while (std::getline(file, line)) {
            if (line.rfind("## ", 0) == 0 && !current.empty()) {
                chunks.push_back({0, "[" + fname + "]\n" + current});
                current.clear();
            }
            current += line + "\n";
        }
        if (!current.empty()) chunks.push_back({0, "[" + fname + "]\n" + current});
    }

    for (auto& c : chunks) {
        auto c_tokens = tokenize(c.text);
        for (const auto& qt : q_tokens) {
            if (qt.size() < 3) continue;
            c.score += std::count(c_tokens.begin(), c_tokens.end(), qt);
        }
    }

    std::sort(chunks.begin(), chunks.end(), [](const Chunk& a, const Chunk& b){ return a.score > b.score; });

    int limit = std::min(2, (int)chunks.size());
    for (int i = 0; i < limit; ++i) {
        if (chunks[i].score == 0) continue;
        std::cout << chunks[i].text << "\n---\n";
    }
    return 0;
}