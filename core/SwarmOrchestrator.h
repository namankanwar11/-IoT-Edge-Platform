#pragma once
#include "Agent.h"
#include "LLMEngine.h"
#include <string>
#include <map>
#include <vector>

struct SwarmResult {
    std::string responseText;
    double totalGenTimeSec = 0;
    int totalTokens = 0;
};

class SwarmOrchestrator {
public:
    SwarmOrchestrator();
    void registerAgent(const std::string& id, const Agent& agent);
    SwarmResult runIterativeTask(const std::string& rawInput);
    std::string runIoTDecision(const std::string& sensorData);
    
private:
    LLMEngine engine;
    std::map<std::string, Agent> agents;
    std::map<std::string, double> modelWeights;
    std::map<std::string, double> modelVelocity;
    std::map<std::string, double> timingStats;
    std::string currentLoadedModel;
    int currentStage = 0;
    const double momentum = 0.9;
    const double learningRate = 0.1;

    // Internal methods
    std::string runAgent(const std::string& agentId, const std::string& input);
    std::string loadKnowledgeBaseRAG(const std::string& query);
    std::string performWebSearch(const std::string& query);
    std::string runMultiAgentDebate(const std::string& initialPlan, const std::string& task);
    std::string generateUnitTests(const std::string& plan, const std::string& lang);
    std::string runSecurityAudit(const std::string& code);
    std::string executeScript(const std::string& filepath, const std::string& lang);
    std::string saveArtifact(const std::string& content, const std::string& taskName, const std::string& lang);
    
    bool checkSkillLibrary(const std::string& task, std::string& outCode);
    void saveSkillToLibrary(const std::string& task, const std::string& code);
    
    void updateModelMomentum(const std::string& modelName, double reward);
    void updateModelNesterov(const std::string& modelName, double reward);
    std::string selectBestModelForTask(const std::string& task);
    
    void saveMomentumWeights();
    void loadMomentumWeights();
};
