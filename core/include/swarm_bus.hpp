#ifndef SWARM_BUS_HPP
#define SWARM_BUS_HPP

#include <string>
#include <functional>
#include <map>
#include <vector>
#include <mutex>
#include "nlohmann/json.hpp"

using json = nlohmann::json;

class SwarmBus {
public:
    using Callback = std::function<void(const json&)>;
    using SubscriptionId = unsigned int;

    SubscriptionId subscribe(const std::string& topic, Callback callback);
    void unsubscribe(SubscriptionId id);
    void publish(const std::string& topic, const json& payload);

private:
    std::mutex mtx;
    std::map<std::string, std::map<SubscriptionId, Callback>> subscribers;
    SubscriptionId next_id = 0;
};

#endif // SWARM_BUS_HPP
