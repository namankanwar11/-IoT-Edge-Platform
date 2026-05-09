#ifndef EVOLUTION_ENGINE_HPP
#define EVOLUTION_ENGINE_HPP

#include <string>
#include <vector>
#include "nlohmann/json.hpp"

using json = nlohmann::json;

struct CodeSpecimen {
    std::string id;
    std::string code;
    float fitness;
    int generation;
};

struct TestCase {
    std::string input;
    std::string expected_output;
};

class EvolutionEngine {
public:
    EvolutionEngine();
    std::vector<CodeSpecimen> spawn_population(int size, const std::string& base_code);
    float evaluate_fitness(CodeSpecimen& specimen, const std::vector<TestCase>& test_cases);
    CodeSpecimen crossover(const CodeSpecimen& a, const CodeSpecimen& b);
    void mutate(CodeSpecimen& specimen, float mutation_rate);
    CodeSpecimen evolve(int generations, const std::string& base_code, const std::vector<TestCase>& test_cases);

private:
    std::string generate_uuid();
};

#endif // EVOLUTION_ENGINE_HPP
