// Observe the pinned CPU backend without editing it. The benchmark is single-sequence.
#include "llama.h"
#include "ggml-cpu-impl.h"
#include "ggml-backend.h"
#include <omp.h>
#include <cstdlib>
#include <fstream>
#include <cstring>
#include <cstdint>

namespace {
struct alignas(64) RowCount {
    uint64_t xxs = 0, s = 0;
};
RowCount workers[256];
std::ofstream ops, batches;
int batch_no = 0;
}

// Count logical bytes supplied to IQ3 dot products, including repeated rows.
// One Q8_K input vector and one compressed weight row per call in b8180.
#define DOT_ARGS int n, float *out, size_t bs, const void *x, size_t bx, const void *y, size_t by, int nrc
#define COUNT_DOT(name, field, bytes) \
    extern "C" void __real_##name(DOT_ARGS); \
    extern "C" void __wrap_##name(DOT_ARGS) { \
        const int thread = omp_get_thread_num(); \
        if (thread >= 256 || nrc != 1 || n % 256) std::abort(); \
        workers[thread].field += uint64_t(n / 256) * (bytes); \
        __real_##name(n, out, bs, x, bx, y, by, nrc); \
    }
COUNT_DOT(ggml_vec_dot_iq3_xxs_q8_K, xxs, 98)
COUNT_DOT(ggml_vec_dot_iq3_s_q8_K, s, 110)

extern "C" bool __real_ggml_cpu_extra_compute_forward(ggml_compute_params *, ggml_tensor *);
extern "C" bool __wrap_ggml_cpu_extra_compute_forward(ggml_compute_params *params, ggml_tensor *op) {
    if (params->ith == 0 && batch_no) {
        for (auto *w : op->src) {
            if (!w || !w->buffer || ggml_backend_buffer_get_usage(w->buffer) != GGML_BACKEND_BUFFER_USAGE_WEIGHTS)
                continue;
            ops << batch_no << ',' << ggml_op_name(op->op) << ',' << w->name << ','
                << ggml_type_name(w->type) << ',' << ggml_nbytes(w) << ',' << w->ne[1] << ',' << w->ne[2] << ',';
            if (op->op == GGML_OP_MUL_MAT_ID) {
                auto *ids = op->src[2];
                if (w != op->src[0] || ids->type != GGML_TYPE_I32 || ids->ne[0] != 8 || w->ne[2] != 128)
                    std::abort();
                for (int t = 0; t < ids->ne[1]; ++t) {
                    for (int j = 0; j < ids->ne[0]; ++j) {
                        int32_t id;
                        std::memcpy(&id, static_cast<char *>(ids->data) + t*ids->nb[1] + j*ids->nb[0], sizeof(id));
                        ops << id << ' ';
                    }
                }
            }
            ops << '\n';
        }
    }
    return __real_ggml_cpu_extra_compute_forward(params, op);
}

extern "C" int32_t __real_llama_decode(llama_context *, llama_batch);
extern "C" int32_t __wrap_llama_decode(llama_context *ctx, llama_batch batch) {
    if (!batch_no) {
        ops.open("operations.csv");
        batches.open("batches.csv");
        ops << "batch,op,tensor,type,bytes,rows,experts,ids\n";
        batches << "batch,layers,tokens,xxs_bytes,s_bytes,input_ids\n";
    }
    ++batch_no;
    for (auto &r : workers) r = {};
    int32_t result = __real_llama_decode(ctx, batch);
    llama_synchronize(ctx);
    RowCount sum;
    for (const auto &r : workers) { sum.xxs += r.xxs; sum.s += r.s; }
    batches << batch_no << ',' << llama_model_n_layer(llama_get_model(ctx)) << ','
            << batch.n_tokens << ',' << sum.xxs << ',' << sum.s << ',';
    for (int i = 0; i < batch.n_tokens; ++i) batches << batch.token[i] << ' ';
    batches << std::endl;
    if (!ops || !batches) std::abort();
    return result;
}
