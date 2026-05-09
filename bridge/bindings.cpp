#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "evolution_engine.hpp"
#include "swarm_bus.hpp"
#include "nlohmann/json.hpp"

namespace py = pybind11;
using json = nlohmann::json;

// JSON <-> py::object conversion
namespace pybind11 { namespace detail {
    template <> struct type_caster<json> {
    public:
        PYBIND11_TYPE_CASTER(json, _("json"));

        bool load(handle src, bool) {
            try {
                value = json::parse(py::str(src));
                return true;
            } catch (const std::exception& e) {
                return false;
            }
        }

        static handle cast(const json& src, return_value_policy, handle) {
            return py::str(src.dump());
        }
    };
}}

PYBIND11_MODULE(_microswarm, m) {
    m.doc() = "Python bindings for MICRO-SWARM C++ core";

    py::class_<CodeSpecimen>(m, "CodeSpecimen")
        .def(py::init<>())
        .def_readwrite("id", &CodeSpecimen::id)
        .def_readwrite("code", &CodeSpecimen::code)
        .def_readwrite("fitness", &CodeSpecimen::fitness)
        .def_readwrite("generation", &CodeSpecimen::generation);

    py::class_<TestCase>(m, "TestCase")
        .def(py::init<>())
        .def_readwrite("input", &TestCase::input)
        .def_readwrite("expected_output", &TestCase::expected_output);

    py::class_<EvolutionEngine>(m, "EvolutionEngine")
        .def(py::init<>())
        .def("spawn_population", &EvolutionEngine::spawn_population)
        .def("evaluate_fitness", &EvolutionEngine::evaluate_fitness)
        .def("crossover", &EvolutionEngine::crossover)
        .def("mutate", &EvolutionEngine::mutate)
        .def("evolve", &EvolutionEngine::evolve);

    py::class_<SwarmBus>(m, "SwarmBus")
        .def(py::init<>())
        .def("subscribe", [](SwarmBus &self, const std::string &topic, py::function callback) {
            return self.subscribe(topic, [callback](const json& payload) {
                py::gil_scoped_acquire acquire;
                try {
                    callback(payload);
                } catch (py::error_already_set &e) {
                    py::print(e.what());
                }
            });
        })
        .def("unsubscribe", &SwarmBus::unsubscribe)
        .def("publish", &SwarmBus::publish);
}
