#pragma once
#include <iostream>
#include <sstream>
#include <string>
#include <mutex>

class LogStreamBuf : public std::streambuf {
    std::streambuf* original;
    std::string buffer;
    std::mutex mtx;
public:
    LogStreamBuf(std::ostream& stream) : original(stream.rdbuf()) {
        stream.rdbuf(this);
    }
    ~LogStreamBuf() {
        std::cout.rdbuf(original);
    }
    
    std::string getLogs() {
        std::lock_guard<std::mutex> lock(mtx);
        std::string copy = buffer;
        buffer.clear();
        return copy;
    }

protected:
    virtual int_type overflow(int_type c) override {
        if (c != EOF) {
            char ch = static_cast<char>(c);
            original->sputc(ch); // print to original terminal
            std::lock_guard<std::mutex> lock(mtx);
            buffer += ch;
        }
        return c;
    }
    
    virtual std::streamsize xsputn(const char* s, std::streamsize n) override {
        original->sputn(s, n); // print to original terminal
        std::lock_guard<std::mutex> lock(mtx);
        buffer.append(s, n);
        return n;
    }
};
