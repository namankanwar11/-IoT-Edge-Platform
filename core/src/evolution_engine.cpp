#include "evolution_engine.hpp"
#include <iostream>
#include <thread>
#include <random>
#include <algorithm>
#include <uuid.h> // Assuming a UUID library is available

EvolutionEngine::EvolutionEngine() {}

std::string EvolutionEngine::generate_uuid() {
    std::random_device rd;
    auto seed_data = std::array<int, std::mt19937::state_size> {};
    std::generate(std::begin(seed_data), std::end(seed_data), std::ref(rd));
    std::seed_seq seq(std::begin(seed_data), std::end(seed_data));
    std::mt19937 generator(seq);
    uuids::uuid_random_generator gen{generator};
    return uuids::to_string(gen());
}

std::vector<CodeSpecimen> EvolutionEngine::spawn_population(int size, const std::string& base_code) {
    std::vector<CodeSpecimen> population;
    for (int i = 0; i < size; ++i) {
        population.push_back({generate_uuid(), base_code, 0.0f, 0});
    }
    return population;
}

float EvolutionEngine::evaluate_fitness(CodeSpecimen& specimen, const std::vector<TestCase>& test_cases) {
    // Placeholder for actual code execution in a sandbox
    specimen.fitness = static_cast <float> (rand()) / static_cast <float> (RAND_MAX);
    return specimen.fitness;
}

CodeSpecimen EvolutionEngine::crossover(const CodeSpecimen& a, const CodeSpecimen& b) {
    std::string child_code = a.code.substr(0, a.code.length() / 2) + b.code.substr(b.code.length() / 2);
    return {generate_uuid(), child_code, 0.0f, a.generation + 1};
}

void EvolutionEngine::mutate(CodeSpecimen& specimen, float mutation_rate) {
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_real_distribution<> dis(0.0, 1.0);

    for (char& c : specimen.code) {
        if (dis(gen) < mutation_rate) {
            c = static_cast<char>(32 + (rand() % 95)); // Mutate to a random printable ASCII character
        }
    }
}

CodeSpecimen EvolutionEngine::evolve(int generations, const std::string& base_code, const std::vector<TestCase>& test_cases) {
    std::vector<CodeSpecimen> population = spawn_population(10, base_code);
    CodeSpecimen best_specimen = population[0];

    for (int gen = 0; gen < generations; ++gen) {
        std::vector<std::thread> threads;
        for (auto& specimen : population) {
            threads.emplace_back([this, &specimen, &test_cases]() {
                evaluate_fitness(specimen, test_cases);
            });
        }
        for (auto& t : threads) {
            t.join();
        }

        std::sort(population.begin(), population.end(), [](const CodeSpecimen& a, const CodeSpecimen& b) {
            return a.fitness > b.fitness;
        });

        if (population[0].fitness > best_specimen.fitness) {
            best_specimen = population[0];
        }

        std::vector<CodeSpecimen> new_population;
        new_population.push_back(population[0]); // Elitism

        for (size_t i = 1; i < population.size(); ++i) {
            CodeSpecimen parent1 = population[rand() % (population.size() / 2)];
            CodeSpecimen parent2 = population[rand() % (population.size() / 2)];
            CodeSpecimen child = crossover(parent1, parent2);
            mutate(child, 0.1f);
            new_population.push_back(child);
        }
        population = new_population;
        std::cout << "Generation " << gen << " Best Fitness: " << best_specimen.fitness << std::endl;
    }

    return best_specimen;
}
