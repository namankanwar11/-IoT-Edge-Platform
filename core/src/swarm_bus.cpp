#include "swarm_bus.hpp"

SwarmBus::SubscriptionId SwarmBus::subscribe(const std::string& topic, Callback callback) {
    std::lock_guard<std::mutex> lock(mtx);
    SubscriptionId id = next_id++;
    subscribers[topic][id] = callback;
    return id;
}

void SwarmBus::unsubscribe(SubscriptionId id) {
    std::lock_guard<std::mutex> lock(mtx);
    for (auto& pair : subscribers) {
        if (pair.second.count(id)) {
            pair.second.erase(id);
            return;
        }
    }
}

void SwarmBus::publish(const std::string& topic, const json& payload) {
    std::lock_guard<std::mutex> lock(mtx);
    if (subscribers.count(topic)) {
        for (const auto& pair : subscribers[topic]) {
            pair.second(payload);
        }
    }
}
