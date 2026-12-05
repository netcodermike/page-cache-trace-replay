#include <charconv>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iterator>
#include <list>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <unordered_map>
#include <vector>

using Page = std::uint64_t;

static Page number(std::string_view value) {
    Page result = 0;
    const auto parsed = std::from_chars(value.data(), value.data() + value.size(), result);
    if (parsed.ec != std::errc{} || parsed.ptr != value.data() + value.size()) {
        throw std::invalid_argument("Expected a whole, nonnegative number.");
    }
    return result;
}

class Cache {
public:
    Cache(std::size_t capacity, bool use_recency) : capacity_(capacity), use_recency_(use_recency) {}

    std::string reference(Page page) {
        const auto entry = members_.find(page);
        if (entry != members_.end()) {
            ++hits_;
            if (use_recency_) {
                positions_.splice(positions_.end(), positions_, entry->second);
            }
            return "hit";
        }
        ++misses_;
        std::string action = "miss";
        if (positions_.size() == capacity_) {
            const Page victim = positions_.front();
            positions_.pop_front();
            members_.erase(victim);
            action += ":" + std::to_string(victim);
        }
        positions_.push_back(page);
        members_.emplace(page, std::prev(positions_.end()));
        return action;
    }

    std::size_t hits() const { return hits_; }
    std::size_t misses() const { return misses_; }

private:
    std::size_t capacity_;
    bool use_recency_;
    std::list<Page> positions_;
    std::unordered_map<Page, std::list<Page>::iterator> members_;
    std::size_t hits_ = 0;
    std::size_t misses_ = 0;
};

static std::vector<Page> read_trace(const char *path) {
    std::ifstream file(path);
    if (!file) {
        throw std::runtime_error("Could not open the reference list.");
    }
    std::vector<Page> references;
    std::string token;
    while (file >> token) {
        references.push_back(number(token));
    }
    if (file.bad() || !file.eof() || references.empty()) {
        throw std::runtime_error("Expected a nonempty list of page references.");
    }
    return references;
}

int main(int argc, char *argv[]) {
    try {
        if (argc != 3) {
            throw std::invalid_argument("Usage: cache-trace references.txt frames");
        }
        const Page capacity = number(argv[2]);
        if (capacity < 1 || capacity > 1024) {
            throw std::invalid_argument("Choose from 1 to 1024 frames.");
        }
        const auto trace = read_trace(argv[1]);
        Cache fifo(static_cast<std::size_t>(capacity), false);
        Cache lru(static_cast<std::size_t>(capacity), true);
        std::cout << "Frames: " << capacity << " | References: " << trace.size() << '\n';
        std::cout << "step\tpage\tFIFO\tLRU\n";
        for (std::size_t index = 0; index < trace.size(); ++index) {
            const Page page = trace[index];
            std::cout << index + 1 << '\t' << page << '\t' << fifo.reference(page) << '\t' << lru.reference(page) << '\n';
        }
        std::cout << "FIFO: " << fifo.hits() << " hits, " << fifo.misses() << " misses\n";
        std::cout << "LRU: " << lru.hits() << " hits, " << lru.misses() << " misses\n";
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
    return 0;
}
