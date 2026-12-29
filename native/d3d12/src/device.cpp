// The device: made here or taken over from QRhi, its messages, the late releases and the names Python uses.
#include "gpu.h"

#include <d3d12/d3d12-backend.h>  // NVRHI's own types: the sampler descriptors patched in (resources.cpp)

#include <algorithm>
#include <map>

#pragma comment(lib, "d3d12.lib")
#pragma comment(lib, "dxgi.lib")
#pragma comment(lib, "dxguid.lib")

namespace gpu {

void MessageLog::message(nvrhi::MessageSeverity severity, const char* text) {
    static const char* names[] = {"info", "warning", "error", "fatal"};
    std::lock_guard<std::mutex> hold(lock_);
    if (severity >= nvrhi::MessageSeverity::Error) errors_++;
    if (lines_.size() < 4096) lines_.push_back(std::string(names[int(severity)]) + ": " + text);
}

std::vector<std::string> MessageLog::take() {
    std::lock_guard<std::mutex> hold(lock_);
    std::vector<std::string> out;
    out.swap(lines_);
    return out;
}

nvrhi::Format format_named(const std::string& name) {
    static std::map<std::string, nvrhi::Format> names = [] {
        std::map<std::string, nvrhi::Format> m;
        for (int f = 0; f < int(nvrhi::Format::COUNT); f++)
            m[nvrhi::getFormatInfo(nvrhi::Format(f)).name] = nvrhi::Format(f);
        return m;
    }();
    if (name.empty()) return nvrhi::Format::UNKNOWN;
    auto it = names.find(name);
    if (it == names.end()) throw Error("unknown format " + name);
    return it->second;
}

std::string format_name(nvrhi::Format format) { return nvrhi::getFormatInfo(format).name; }

nvrhi::ShaderType stage_named(const std::string& name) {
    static const std::map<std::string, nvrhi::ShaderType> names = {
        {"vs", nvrhi::ShaderType::Vertex},  {"ps", nvrhi::ShaderType::Pixel},
        {"cs", nvrhi::ShaderType::Compute}, {"gs", nvrhi::ShaderType::Geometry},
        {"hs", nvrhi::ShaderType::Hull},    {"ds", nvrhi::ShaderType::Domain},
        {"all", nvrhi::ShaderType::All},    {"graphics", nvrhi::ShaderType::AllGraphics}};
    auto it = names.find(name);
    if (it == names.end()) throw Error("unknown stage " + name);
    return it->second;
}

nvrhi::ResourceType kind_named(const std::string& name) {
    using R = nvrhi::ResourceType;
    static const std::map<std::string, R> names = {
        {"texture", R::Texture_SRV},          {"rwtexture", R::Texture_UAV},
        {"typed", R::TypedBuffer_SRV},        {"rwtyped", R::TypedBuffer_UAV},
        {"structured", R::StructuredBuffer_SRV}, {"rwstructured", R::StructuredBuffer_UAV},
        {"raw", R::RawBuffer_SRV},            {"rwraw", R::RawBuffer_UAV},
        {"cbuffer", R::ConstantBuffer},       {"volatile", R::VolatileConstantBuffer},
        {"sampler", R::Sampler},              {"push", R::PushConstants}};
    auto it = names.find(name);
    if (it == names.end()) throw Error("unknown binding kind " + name);
    return it->second;
}

nvrhi::ComparisonFunc compare_named(const std::string& name) {
    using C = nvrhi::ComparisonFunc;
    static const std::map<std::string, C> names = {
        {"never", C::Never}, {"less", C::Less},       {"equal", C::Equal},          {"less_equal", C::LessOrEqual},
        {"greater", C::Greater}, {"not_equal", C::NotEqual}, {"greater_equal", C::GreaterOrEqual}, {"always", C::Always}};
    auto it = names.find(name);
    if (it == names.end()) throw Error("unknown comparison " + name);
    return it->second;
}

nvrhi::ResourceStates state_named(const std::string& name) {
    using S = nvrhi::ResourceStates;
    static const std::map<std::string, S> names = {
        {"common", S::Common},           {"shader_resource", S::ShaderResource}, {"render_target", S::RenderTarget},
        {"depth_write", S::DepthWrite},  {"depth_read", S::DepthRead},           {"uav", S::UnorderedAccess},
        {"copy_source", S::CopySource},  {"copy_dest", S::CopyDest},             {"vertex", S::VertexBuffer},
        {"index", S::IndexBuffer},       {"constant", S::ConstantBuffer},        {"present", S::Present}};
    auto it = names.find(name);
    if (it == names.end()) throw Error("unknown resource state " + name);
    return it->second;
}

// Runs the base release on purpose: a Pipeline's extra release (``making.reset()``) has already run, its member is gone.
Held::~Held() { release(); }

void Held::release() {
    if (handle && device) device->release_late(handle.Get());
    handle = nullptr;
}

Draw::~Draw() {
    if (!held_by) return;
    try {
        for (auto& h : held)
            if (h) held_by->release_late(h.Get());
    } catch (...) {  // a destructor's call: a failed hold is a set freed early, as ``sync_heaps`` counts for heaps
        held_by->heap_hold_failures++;
    }
}

uint64_t Buffer::gpu_address() const {
    if (!handle) throw Error("the buffer was released");
    auto* res = static_cast<ID3D12Resource*>(get()->getNativeObject(nvrhi::ObjectTypes::D3D12_Resource).pointer);
    return res ? res->GetGPUVirtualAddress() : 0;
}

nvrhi::IGraphicsPipeline* Pipeline::graphics() const {
    if (compute) throw Error("a compute pipeline where a graphics one was wanted");
    return static_cast<nvrhi::IGraphicsPipeline*>(handle.Get());
}

nvrhi::IComputePipeline* Pipeline::compute_pipeline() const {
    if (!compute) throw Error("a graphics pipeline where a compute one was wanted");
    return static_cast<nvrhi::IComputePipeline*>(handle.Get());
}

nvrhi::IBuffer* Buffer::live() const {
    if (!handle) throw Error("a released buffer");
    return static_cast<nvrhi::IBuffer*>(handle.Get());
}

nvrhi::ITexture* Texture::live() const {
    if (!handle) throw Error("a released texture");
    return static_cast<nvrhi::ITexture*>(handle.Get());
}

nvrhi::IStagingTexture* Staging::live() const {
    if (!handle) throw Error("a released staging texture");
    return static_cast<nvrhi::IStagingTexture*>(handle.Get());
}

static void make_nvrhi(Device* d) {
    nvrhi::d3d12::DeviceDesc desc;
    desc.errorCB = &d->log;
    desc.pDevice = d->d3d.Get();
    desc.pGraphicsCommandQueue = d->queue.Get();
    desc.shaderResourceViewHeapSize = d->view_heap_size;  // the island's maps and the frame's tables [ours]
    desc.samplerHeapSize = 2048;
    desc.enableEnhancedBarriers = false;  // QRhi's list records legacy barriers; keep one kind on a shared queue
    nvrhi::DeviceHandle made = nvrhi::d3d12::createDevice(desc);
    if (!made) throw Error("NVRHI made no device");
    d->native = static_cast<nvrhi::d3d12::IDevice*>(made.Get());
    d->nv = d->debug ? nvrhi::validation::createValidationLayer(made) : made;  // QRhi's device too, when it has one
    d->view_heap = d->native->getDescriptorHeap(nvrhi::d3d12::DescriptorHeapType::ShaderResourceView)
                       ->getShaderVisibleHeap();
    d->sampler_heap = d->native->getDescriptorHeap(nvrhi::d3d12::DescriptorHeapType::Sampler)->getShaderVisibleHeap();
}

Device* Device::attach(uintptr_t device, uintptr_t queue) {
    if (!device || !queue) throw Error("no device or queue to take over");
    auto owner = std::make_unique<Device>();  // freed when ``make_nvrhi`` throws
    Device* d = owner.get();
    d->d3d = reinterpret_cast<ID3D12Device*>(device);  // a reference of our own (ComPtr adds one)
    d->queue = reinterpret_cast<ID3D12CommandQueue*>(queue);
    d->d3d.As(&d->info_queue);  // there when QRhi made the device with the debug layer
    d->debug = d->info_queue != nullptr;
    make_nvrhi(d);
    return owner.release();
}

// The layer and GPU-based validation are switches of the process that must come before its first device, QRhi's
// too: a view asks for them here before QRhi makes its device (QRhi has no switch for the validation).
static std::mutex g_debug_lock;
static DebugSwitches g_debug_on;

static DebugSwitches enable_debug_state() {
    std::lock_guard<std::mutex> hold(g_debug_lock);
    return g_debug_on;
}

DebugSwitches enable_debug(bool gpu_validation) {
    std::mutex& lock = g_debug_lock;
    DebugSwitches& on = g_debug_on;
    std::lock_guard<std::mutex> hold(lock);
    ComPtr<ID3D12Debug> layer;
    if (!on.layer && SUCCEEDED(D3D12GetDebugInterface(IID_PPV_ARGS(&layer)))) {  // only with Windows' Graphics Tools
        layer->EnableDebugLayer();
        on.layer = true;
    }
    ComPtr<ID3D12Debug1> more;
    if (on.layer && gpu_validation && !on.gpu_validation && SUCCEEDED(D3D12GetDebugInterface(IID_PPV_ARGS(&more)))) {
        more->SetEnableGPUBasedValidation(TRUE);  // before the device: it checks the GPU's own reads
        on.gpu_validation = true;
    }
    return on;
}

Device* Device::create(bool debug, int adapter, bool gpu_validation, uint32_t view_heap_size) {
    auto owner = std::make_unique<Device>();  // freed by any throw below
    Device* d = owner.get();
    d->owned = true;
    d->view_heap_size = view_heap_size;
    // the layer is the process's: a device made after a debug one has it whatever ``debug`` says
    DebugSwitches on = debug ? enable_debug(gpu_validation) : enable_debug_state();
    d->debug = on.layer;
    d->gpu_validation = on.gpu_validation;
    ComPtr<IDXGIFactory6> factory;
    if (FAILED(CreateDXGIFactory2(0, IID_PPV_ARGS(&factory)))) throw Error("no DXGI factory");
    ComPtr<IDXGIAdapter1> chosen;
    if (adapter == WARP) factory->EnumWarpAdapter(IID_PPV_ARGS(&chosen));  // software: no GPU needed (tests, CI)
    for (UINT i = 0; adapter != WARP && (adapter < 0 || UINT(adapter) >= i); i++) {
        ComPtr<IDXGIAdapter1> a;
        if (factory->EnumAdapterByGpuPreference(i, DXGI_GPU_PREFERENCE_HIGH_PERFORMANCE, IID_PPV_ARGS(&a)) ==
            DXGI_ERROR_NOT_FOUND)
            break;
        if (adapter < 0 || UINT(adapter) == i) {
            chosen = a;
            break;
        }
    }
    if (!chosen && (adapter >= 0 || adapter == WARP)) {  // an index past the adapters, or no software adapter: not the default one in its place
        throw Error(adapter == WARP ? "no software adapter" : "no adapter " + std::to_string(adapter));
    }
    HRESULT hr = D3D12CreateDevice(chosen.Get(), D3D_FEATURE_LEVEL_12_0, IID_PPV_ARGS(&d->d3d));
    if (FAILED(hr)) {
        char code[32];
        snprintf(code, sizeof(code), "0x%08x", unsigned(hr));
        // the layer switched on after a device was made here fails the next ones: it is a switch for the first
        throw Error(std::string("D3D12CreateDevice failed (") + code + ")" +
                    (debug ? "; the debug layer must be on before the process's first device" : ""));
    }
    D3D12_COMMAND_QUEUE_DESC q{};
    q.Type = D3D12_COMMAND_LIST_TYPE_DIRECT;
    if (FAILED(d->d3d->CreateCommandQueue(&q, IID_PPV_ARGS(&d->queue)))) throw Error("CreateCommandQueue failed");
    if (d->debug) d->d3d.As(&d->info_queue);
    make_nvrhi(d);
    return owner.release();
}

Device::~Device() {
    works.reset();  // its workers stopped and joined: they make pipelines on this device
    if (nv) flush_submits();
    kept.clear();
    spare.clear();
    if (nv) nv->waitForIdle();
    std::lock_guard<std::mutex> hold(late_lock);
    late.clear();
    late_heaps.clear();
    nv = nullptr;
}

void Device::release_late(nvrhi::IResource* handle) {
    std::lock_guard<std::mutex> hold(late_lock);
    late.emplace_back(frame, handle);
}

void Device::release_late(ID3D12DescriptorHeap* heap) {
    std::lock_guard<std::mutex> hold(late_lock);
    late_heaps.emplace_back(frame, heap);
    heap_growths++;
}

void Device::sync_heaps() noexcept {
    try {
        // std::addressof: WRL's ``operator&`` releases the pointer it is taken of
        const std::pair<nvrhi::d3d12::DescriptorHeapType, ComPtr<ID3D12DescriptorHeap>*> held[] = {
            {nvrhi::d3d12::DescriptorHeapType::ShaderResourceView, std::addressof(view_heap)},
            {nvrhi::d3d12::DescriptorHeapType::Sampler, std::addressof(sampler_heap)}};
        for (const auto& [type, mine] : held) {
            ID3D12DescriptorHeap* now = native->getDescriptorHeap(type)->getShaderVisibleHeap();
            if (now == mine->Get()) continue;
            ComPtr<ID3D12DescriptorHeap> old = *mine;
            *mine = now;
            if (old) release_late(old.Get());
        }
    } catch (...) {  // a destructor's call: a failed hold is a heap freed early, not a second failure
        heap_hold_failures++;
    }
}

void Device::end_frame() {
    sync_heaps();  // a growth by a call that has no HeapWatch (a clear's UAV descriptor)
    frame++;
    {
        std::lock_guard<std::mutex> hold(late_lock);
        while (!late.empty() && late.front().first + keep_frames <= frame) late.pop_front();
        while (!late_heaps.empty() && late_heaps.front().first + keep_frames <= frame) late_heaps.pop_front();
    }
    nv->runGarbageCollection();
}

void Device::defer_submits(bool on) {
    if (!on) flush_submits();
    std::lock_guard<std::mutex> hold(defer_lock);
    defer = on;
    defer_thread = on ? std::this_thread::get_id() : std::thread::id();
}

bool Device::defers() {
    std::lock_guard<std::mutex> hold(defer_lock);
    return defer && defer_thread == std::this_thread::get_id();
}

nvrhi::CommandListHandle Device::take_list() {
    {
        std::lock_guard<std::mutex> hold(defer_lock);
        if (!spare.empty()) {
            auto out = spare.back();
            spare.pop_back();
            return out;
        }
    }
    auto out = nv->createCommandList(nvrhi::CommandListParameters().setEnableImmediateExecution(false));
    if (!out) throw Error("NVRHI made no command list");
    return out;
}

void Device::keep_list(nvrhi::CommandListHandle list) {
    std::lock_guard<std::mutex> hold(defer_lock);
    kept.push_back(std::move(list));
}

void Device::flush_submits() {
    std::vector<nvrhi::CommandListHandle> go;
    {
        std::lock_guard<std::mutex> hold(defer_lock);
        go.swap(kept);
    }
    if (go.empty()) return;
    std::vector<nvrhi::ICommandList*> raw;
    raw.reserve(go.size());
    for (auto& list : go) raw.push_back(list.Get());
    nv->executeCommandLists(raw.data(), raw.size());
    std::lock_guard<std::mutex> hold(defer_lock);
    for (auto& list : go)
        if (spare.size() < 32) spare.push_back(std::move(list));  // submitted: it can be opened again
}

void Device::wait_idle() {
    flush_submits();
    nv->waitForIdle();
    std::lock_guard<std::mutex> hold(late_lock);
    late.clear();
    nv->runGarbageCollection();
}

static const char* layer_severity(D3D12_MESSAGE_SEVERITY severity) {
    switch (severity) {
    case D3D12_MESSAGE_SEVERITY_CORRUPTION: return "corruption";
    case D3D12_MESSAGE_SEVERITY_ERROR: return "error";
    case D3D12_MESSAGE_SEVERITY_WARNING: return "warning";
    case D3D12_MESSAGE_SEVERITY_INFO: return "info";
    default: return "message";
    }
}

// The debug layer's stored messages: the corruptions and errors among them counted, each added to ``lines`` (up to
// 4096 of them) where it is asked for
static int read_layer(ID3D12InfoQueue* queue, std::vector<std::string>* lines) {
    int errors = 0;
    UINT64 n = queue->GetNumStoredMessages();
    for (UINT64 i = 0; i < n; i++) {
        SIZE_T size = 0;
        if (FAILED(queue->GetMessage(i, nullptr, &size)) || size < sizeof(D3D12_MESSAGE)) continue;
        std::vector<char> raw(size);
        auto* m = reinterpret_cast<D3D12_MESSAGE*>(raw.data());
        if (FAILED(queue->GetMessage(i, m, &size))) continue;
        if (m->Severity <= D3D12_MESSAGE_SEVERITY_ERROR) errors++;
        if (lines && lines->size() < 4096)  // the description's length counts its NUL
            lines->push_back(std::string("d3d12 ") + layer_severity(m->Severity) + " #" + std::to_string(int(m->ID)) +
                             ": " + m->pDescription);
    }
    return errors;
}

std::vector<std::string> Device::messages() {
    std::vector<std::string> out = log.take();
    if (info_queue) {
        layer_errors += read_layer(info_queue.Get(), &out);
        info_queue->ClearStoredMessages();
    }
    return out;
}

int Device::error_count() {
    return log.errors() + layer_errors + (info_queue ? read_layer(info_queue.Get(), nullptr) : 0);
}

std::string Device::adapter_name() const {
    LUID luid = d3d->GetAdapterLuid();
    ComPtr<IDXGIFactory4> factory;
    ComPtr<IDXGIAdapter1> adapter;
    if (FAILED(CreateDXGIFactory2(0, IID_PPV_ARGS(&factory))) ||
        FAILED(factory->EnumAdapterByLuid(luid, IID_PPV_ARGS(&adapter))))
        return "";
    DXGI_ADAPTER_DESC1 desc;
    adapter->GetDesc1(&desc);
    std::wstring w(desc.Description);
    std::string out;
    for (wchar_t c : w) out.push_back(c < 128 ? char(c) : '?');
    return out;
}

std::pair<uint64_t, uint64_t> Device::video_memory() const {
    // this process's use of the adapter's own memory and the budget Windows gives it (native-backend.md 15)
    LUID luid = d3d->GetAdapterLuid();
    ComPtr<IDXGIFactory4> factory;
    ComPtr<IDXGIAdapter3> adapter;
    DXGI_QUERY_VIDEO_MEMORY_INFO info{};
    if (FAILED(CreateDXGIFactory2(0, IID_PPV_ARGS(&factory))) ||
        FAILED(factory->EnumAdapterByLuid(luid, IID_PPV_ARGS(&adapter))) ||
        FAILED(adapter->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &info)))
        return {0, 0};
    return {info.CurrentUsage, info.Budget};
}

int Device::shader_model() const {
    D3D12_FEATURE_DATA_SHADER_MODEL sm{D3D_SHADER_MODEL_6_6};
    while (FAILED(d3d->CheckFeatureSupport(D3D12_FEATURE_SHADER_MODEL, &sm, sizeof(sm))) &&
           sm.HighestShaderModel > D3D_SHADER_MODEL_5_1)
        sm.HighestShaderModel = D3D_SHADER_MODEL(int(sm.HighestShaderModel) - 1);
    return int(sm.HighestShaderModel);
}

int Device::binding_tier() const {
    D3D12_FEATURE_DATA_D3D12_OPTIONS o{};
    if (FAILED(d3d->CheckFeatureSupport(D3D12_FEATURE_D3D12_OPTIONS, &o, sizeof(o)))) return 0;  // 0: unknown
    return int(o.ResourceBindingTier);
}

Timer* Device::timer() {
    auto* t = new Timer();
    t->device = this;
    t->handle = nv->createTimerQuery();
    return t;
}

float Device::timer_ms(Timer& t) {
    if (!nv->pollTimerQuery(t.get())) return -1.0f;
    float s = nv->getTimerQueryTime(t.get());
    nv->resetTimerQuery(t.get());
    return s * 1000.0f;
}

}  // namespace gpu
