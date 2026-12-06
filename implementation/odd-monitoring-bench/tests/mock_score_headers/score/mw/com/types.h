// Test-only mock of Eclipse S-CORE 0.6.0 score/mw/com/types.h for zero-spend compilation,
// cross-process loopback IPC (when ODD_MOCK_BUS_DIR is set), and send-failure injection
// (when ODD_MOCK_FAIL_SEND_SPEC matches a specifier). Never compiled into production S-CORE builds.
#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <functional>
#include <memory>
#include <optional>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

namespace score::mw::com {

namespace detail {

inline std::string SanitizeSpec(const std::string& spec) {
  std::string out;
  out.reserve(spec.size());
  for (char c : spec) {
    if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-' || c == '_') {
      out.push_back(c);
    } else {
      out.push_back('_');
    }
  }
  return out;
}

inline std::optional<std::filesystem::path> MockBusDir(const std::string& spec, const char* ev_name) {
  const char* root = std::getenv("ODD_MOCK_BUS_DIR");
  if (root == nullptr || root[0] == '\0') return std::nullopt;
  return std::filesystem::path(root) / (SanitizeSpec(spec) + "__" + std::string(ev_name));
}

inline bool ShouldFailSend(const std::string& spec) {
  const char* fail_spec = std::getenv("ODD_MOCK_FAIL_SEND_SPEC");
  if (fail_spec == nullptr || fail_spec[0] == '\0') return false;
  return spec == fail_spec;
}

}  // namespace detail

class InstanceSpecifier {
 public:
  static std::optional<InstanceSpecifier> Create(std::string value) {
    if (value.empty()) return std::nullopt;
    return InstanceSpecifier{std::move(value)};
  }
  const std::string& ToString() const noexcept { return value_; }

 private:
  explicit InstanceSpecifier(std::string v) : value_(std::move(v)) {}
  std::string value_;
};

struct HandleType {
  std::string specifier;
};

struct FindServiceHandle {
  int id = 1;
};

template <typename T>
using ServiceHandleContainer = std::vector<T>;

struct MockResult {
  bool ok = true;
  bool has_value() const noexcept { return ok; }
};

template <typename T>
class SampleAllocateePtr {
 public:
  SampleAllocateePtr() : ptr_(std::make_unique<T>()) {}
  T& operator*() { return *ptr_; }
  T* operator->() { return ptr_.get(); }
  const T& operator*() const { return *ptr_; }
  const T* operator->() const { return ptr_.get(); }

 private:
  std::unique_ptr<T> ptr_;
};

template <typename T>
class SamplePtr {
 public:
  explicit SamplePtr(std::shared_ptr<const T> p) : ptr_(std::move(p)) {}
  const T& operator*() const { return *ptr_; }
  const T* operator->() const { return ptr_.get(); }

 private:
  std::shared_ptr<const T> ptr_;
};

template <typename T>
class SkeletonEvent {
 public:
  template <typename Parent>
  SkeletonEvent(Parent& parent, const char* name) : spec_(parent.specifier_.ToString()), name_(name) {}

  std::optional<SampleAllocateePtr<T>> Allocate() { return SampleAllocateePtr<T>{}; }

  MockResult Send(SampleAllocateePtr<T> sample) {
    if (detail::ShouldFailSend(spec_)) {
      return MockResult{false};
    }
    const auto dir_opt = detail::MockBusDir(spec_, name_.c_str());
    if (!dir_opt.has_value()) {
      return MockResult{true};
    }
    static_assert(std::is_trivially_copyable_v<T>);
    std::error_code ec;
    std::filesystem::create_directories(*dir_opt, ec);
    if (ec) return MockResult{false};
    char fname[64];
    std::snprintf(fname, sizeof(fname), "seq_%08llu.bin", static_cast<unsigned long long>(++seq_));
    const auto dst = *dir_opt / fname;
    const auto tmp = *dir_opt / (std::string(fname) + ".tmp");
    {
      std::ofstream ofs(tmp, std::ios::binary | std::ios::trunc);
      if (!ofs.is_open()) return MockResult{false};
      ofs.write(reinterpret_cast<const char*>(&(*sample)), static_cast<std::streamsize>(sizeof(T)));
      ofs.flush();
      if (!ofs.good()) return MockResult{false};
    }
    std::filesystem::rename(tmp, dst, ec);
    return MockResult{!ec};
  }

 private:
  std::string spec_;
  std::string name_;
  std::uint64_t seq_ = 0;
};

template <typename T>
class ProxyEvent {
 public:
  template <typename Parent>
  ProxyEvent(Parent& parent, const char* name) : spec_(parent.handle_.specifier), name_(name) {}

  MockResult Subscribe(std::size_t) { return MockResult{true}; }

  template <typename Callback>
  MockResult GetNewSamples(Callback&& cb, std::size_t max_samples) {
    const auto dir_opt = detail::MockBusDir(spec_, name_.c_str());
    if (!dir_opt.has_value()) {
      return MockResult{true};
    }
    std::error_code ec;
    if (!std::filesystem::is_directory(*dir_opt, ec)) {
      return MockResult{true};
    }
    std::vector<std::filesystem::path> files;
    for (const auto& entry : std::filesystem::directory_iterator(*dir_opt, ec)) {
      if (!entry.is_regular_file()) continue;
      const std::string fn = entry.path().filename().string();
      if (fn.rfind("seq_", 0) == 0 && fn.size() > 4 && fn.substr(fn.size() - 4) == ".bin") {
        if (fn > last_seen_) {
          files.push_back(entry.path());
        }
      }
    }
    std::sort(files.begin(), files.end());
    std::size_t count = 0;
    for (const auto& f : files) {
      if (count >= max_samples) break;
      auto val = std::make_shared<T>();
      std::ifstream ifs(f, std::ios::binary);
      if (!ifs.is_open()) continue;
      ifs.read(reinterpret_cast<char*>(val.get()), static_cast<std::streamsize>(sizeof(T)));
      if (static_cast<std::size_t>(ifs.gcount()) != sizeof(T)) continue;
      last_seen_ = f.filename().string();
      cb(SamplePtr<T>{std::move(val)});
      ++count;
    }
    return MockResult{true};
  }

 private:
  std::string spec_;
  std::string name_;
  std::string last_seen_;
};

struct SkeletonTrait {
  struct Base {
    explicit Base(InstanceSpecifier spec) : specifier_(std::move(spec)) {}
    MockResult OfferService() { return MockResult{true}; }
    void StopOfferService() {}
    InstanceSpecifier specifier_;
  };
  template <typename T>
  using Event = SkeletonEvent<T>;
};

struct ProxyTrait {
  struct Base {
    explicit Base(HandleType h) : handle_(std::move(h)) {}
    HandleType handle_;
  };
  template <typename T>
  using Event = ProxyEvent<T>;
};

template <template <typename> class Interface>
struct AsSkeleton : public Interface<SkeletonTrait> {
  using Interface<SkeletonTrait>::Interface;
  static std::optional<AsSkeleton> Create(InstanceSpecifier spec) { return AsSkeleton{std::move(spec)}; }
};

template <template <typename> class Interface>
struct AsProxy : public Interface<ProxyTrait> {
  using HandleType = score::mw::com::HandleType;
  using Interface<ProxyTrait>::Interface;

  static std::optional<AsProxy> Create(HandleType h) { return AsProxy{std::move(h)}; }

  template <typename Callback>
  static std::optional<FindServiceHandle> StartFindService(Callback&& cb, InstanceSpecifier spec) {
    FindServiceHandle fh{1};
    cb(ServiceHandleContainer<HandleType>{HandleType{spec.ToString()}}, fh);
    return fh;
  }

  static MockResult StopFindService(FindServiceHandle) { return MockResult{true}; }
};

}  // namespace score::mw::com
