#include "sandbox.hpp"
#include <iostream>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <string>
#include <array>

Sandbox::ExecutionResult Sandbox::run(const std::string& code, const std::string& language) {
    // This is a placeholder. A real implementation would need to handle different
    // languages and have robust security measures.
    std::string command = "python -c \"" + code + "\"";
    
    std::array<char, 128> buffer;
    std::string result_stdout;
    std::string result_stderr;
    int exit_code = 0;

    FILE* pipe = _popen(command.c_str(), "r");
    if (!pipe) {
        throw std::runtime_error("popen() failed!");
    }
    while (fgets(buffer.data(), buffer.size(), pipe) != nullptr) {
        result_stdout += buffer.data();
    }

    exit_code = _pclose(pipe);

    return {result_stdout, result_stderr, exit_code};
}
