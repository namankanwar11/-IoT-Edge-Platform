#include "LLMEngine.h"
#include "llama-sampler.h"
#include <iostream>
#include <cstring>
#include <algorithm>
#include <vector>

using Clock = std::chrono::high_resolution_clock;

static void log_silencer(ggml_log_level level, const char * text, void * user_data) {
    (void)level; (void)text; (void)user_data;
}

LLMEngine::LLMEngine() {
    llama_log_set(log_silencer, nullptr);
    llama_backend_init();
}

LLMEngine::~LLMEngine() {
    unloadModel();
    llama_backend_free();
}

bool LLMEngine::loadModel(const std::string& modelPath) {
    auto start = Clock::now(); 
    if (isLoaded()) unloadModel();

    std::cout << "[Engine] Loading model: " << modelPath << "..." << std::endl;

    llama_model_params model_params = llama_model_default_params();
    model = llama_model_load_from_file(modelPath.c_str(), model_params);
    if (!model) return false;

    vocab = llama_model_get_vocab(model);

    // FIX (Bug 3): Create context ONCE during load
    llama_context_params ctx_params = llama_context_default_params();
    ctx_params.n_ctx = 2048; 
    ctx_params.n_batch = 2048; 
    ctx = llama_init_from_model(model, ctx_params);

    if (!ctx) {
        unloadModel();
        return false;
    }

    auto end = Clock::now(); 
    stats.loadTimeMs = std::chrono::duration<double, std::milli>(end - start).count();
    std::cout << "[Metrics] Model Load Time: " << stats.loadTimeMs << " ms" << std::endl;
    return true;
}

void LLMEngine::unloadModel() {
    if (ctx) { llama_free(ctx); ctx = nullptr; }
    if (model) { llama_model_free(model); model = nullptr; }
    vocab = nullptr;
}

bool LLMEngine::isLoaded() const { return model != nullptr; }

void LLMEngine::batch_add_seq(llama_batch &batch, llama_token token, int pos, int32_t seq_id, bool logits) {
    batch.token[batch.n_tokens] = token;
    batch.pos[batch.n_tokens] = pos;
    batch.n_seq_id[batch.n_tokens] = 1;
    batch.seq_id[batch.n_tokens][0] = seq_id;
    batch.logits[batch.n_tokens] = logits;
    batch.n_tokens++;
}

std::string LLMEngine::query(const std::string& prompt, int max_tokens) {
    if (!model || !ctx) return "Error: No model loaded.";

    // FIX (Bug 3): Clear KV cache instead of recreating context
    llama_kv_cache_clear(ctx);

    const int n_prompt_max = -llama_tokenize(vocab, prompt.c_str(), prompt.length(), NULL, 0, true, false);
    std::vector<llama_token> prompt_tokens(n_prompt_max);
    int n_prompt = llama_tokenize(vocab, prompt.c_str(), prompt.length(), prompt_tokens.data(), prompt_tokens.size(), true, false);
    
    if (n_prompt < 0) return "Error: Tokenization failed.";

    llama_batch batch = llama_batch_init(2048, 0, 1);
    for (int i = 0; i < n_prompt; i++) {
        batch_add_seq(batch, prompt_tokens[i], i, 0, false);
    }
    batch.logits[batch.n_tokens - 1] = true;

    if (llama_decode(ctx, batch) != 0) {
        llama_batch_free(batch);
        return "Error: Prompt decoding failed.";
    }

    auto t_start_gen = Clock::now();
    std::string result = "";
    int n_cur = batch.n_tokens;
    stats.tokensGenerated = 0;

    // FIX (Bug 2): Implement Sampling
    auto n_vocab_size = llama_vocab_n_tokens(vocab);
    llama_sampler* sampler = llama_sampler_chain_init(llama_sampler_chain_default_params());
    llama_sampler_chain_add(sampler, llama_sampler_init_top_p(0.9f, 1));
    llama_sampler_chain_add(sampler, llama_sampler_init_dist(time(NULL))); // Random seed for variation

    for (int i = 0; i < max_tokens; i++) {
        llama_token new_token_id = llama_sampler_sample(sampler, ctx, batch.n_tokens - 1);

        if (llama_vocab_is_eog(vocab, new_token_id)) break;

        char buf[256];
        int n = llama_token_to_piece(vocab, new_token_id, buf, sizeof(buf), 0, true);
        
        if (n >= 0) {
            std::string piece(buf, n);
            std::cout << piece << std::flush;
            result += piece;
        }

        stats.tokensGenerated++;

        batch.n_tokens = 0;
        batch_add_seq(batch, new_token_id, n_cur, 0, true);
        n_cur++;

        if (llama_decode(ctx, batch) != 0) break;
    }

    auto t_end_gen = Clock::now();
    stats.generationTimeMs = std::chrono::duration<double, std::milli>(t_end_gen - t_start_gen).count();

    std::cout << std::endl; 
    llama_batch_free(batch);
    llama_sampler_free(sampler);
    
    return result;
}
