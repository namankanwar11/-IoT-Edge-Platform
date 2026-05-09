#ifndef SANDBOX_HPP
#define SANDBOX_HPP

#include <string>

class Sandbox {
public:
    struct ExecutionResult {
        std::string stdout;
        std::string stderr;
        int exit_code;
    };

    ExecutionResult run(const std::string& code, const std::string& language);
};

#endif // SANDBOX_HPP
