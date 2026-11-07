// Bluetooth-local durable storage adapter, backed by real Android Keystore.
// No VaultKeeper service, capability, provisioning or attestation is emulated.
#include <jni.h>
#include <android/log.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
#include <string.h>
#include <stdio.h>

namespace {
constexpr uid_t kBluetoothUid = 1002;
constexpr char kDirectory[] = "/data/misc/bluedroid";
constexpr char kAlias[] = "portkit.bluetooth.keyiv.wrap.v1";
constexpr char kFile[] = "portkit_bt_keyiv.v1.wrap";
constexpr char kTemporary[] = ".portkit_bt_keyiv.v1.tmp";
constexpr char kLockFile[] = "portkit_bt_keyiv.v1.lock";
constexpr char kAad[] = "PortKit/Bluetooth/keyiv/v1/uid1002/slot2";
constexpr char kTag[] = "PortKitBtKeyStore";
pthread_mutex_t gMutex = PTHREAD_MUTEX_INITIALIZER;

void zero(void* p, size_t n) {
    volatile unsigned char* q = static_cast<volatile unsigned char*>(p);
    while (n--) *q++ = 0;
}
bool ok(JNIEnv* e) {
    if (!e->ExceptionCheck()) return true;
    // Do not print exceptions containing provider or private data. Failure is
    // returned to the caller; it is never converted into a successful write.
    e->ExceptionClear();
    __android_log_write(ANDROID_LOG_ERROR, kTag, "Java crypto operation failed");
    return false;
}
JavaVM* currentVm() {
    using GetVms = jint (*)(JavaVM**, jsize, jsize*);
    auto f = reinterpret_cast<GetVms>(dlsym(RTLD_DEFAULT, "JNI_GetCreatedJavaVMs"));
    void* handle = nullptr;
    if (!f) {
        handle = dlopen("libnativehelper.so", RTLD_NOW | RTLD_NOLOAD);
        if (handle) f = reinterpret_cast<GetVms>(dlsym(handle, "JNI_GetCreatedJavaVMs"));
    }
    JavaVM* vm = nullptr;
    jsize count = 0;
    if (!f || f(&vm, 1, &count) != JNI_OK || count != 1) vm = nullptr;
    if (handle) dlclose(handle);
    return vm;
}
struct JavaScope {
    JavaVM* vm = nullptr;
    JNIEnv* e = nullptr;
    bool attached = false;
    bool frame = false;
    JavaScope() {
        vm = currentVm();
        if (!vm) return;
        jint status = vm->GetEnv(reinterpret_cast<void**>(&e), JNI_VERSION_1_6);
        if (status == JNI_EDETACHED) {
            attached = vm->AttachCurrentThread(&e, nullptr) == JNI_OK;
            if (!attached) e = nullptr;
        } else if (status != JNI_OK) e = nullptr;
        if (e) {
            frame = e->PushLocalFrame(64) == JNI_OK;
            if (!frame) { ok(e); e = nullptr; }
        }
    }
    ~JavaScope() {
        if (frame) e->PopLocalFrame(nullptr);
        if (attached) vm->DetachCurrentThread();
    }
};
jmethodID method(JNIEnv* e, jclass c, const char* name, const char* signature) {
    if (!c) return nullptr;
    jmethodID m = e->GetMethodID(c, name, signature);
    return ok(e) ? m : nullptr;
}
jmethodID staticMethod(JNIEnv* e, jclass c, const char* name, const char* signature) {
    if (!c) return nullptr;
    jmethodID m = e->GetStaticMethodID(c, name, signature);
    return ok(e) ? m : nullptr;
}
jclass cls(JNIEnv* e, const char* name) {
    jclass c = e->FindClass(name);
    return ok(e) ? c : nullptr;
}
jstring text(JNIEnv* e, const char* value) {
    jstring result = e->NewStringUTF(value);
    return ok(e) ? result : nullptr;
}
jbyteArray bytes(JNIEnv* e, const unsigned char* p, int n) {
    jbyteArray a = e->NewByteArray(n);
    if (!ok(e) || !a) return nullptr;
    e->SetByteArrayRegion(a, 0, n, reinterpret_cast<const jbyte*>(p));
    return ok(e) ? a : nullptr;
}
jobject secretKey(JNIEnv* e, bool create) {
    jclass ksClass = cls(e, "java/security/KeyStore");
    jmethodID get = staticMethod(e, ksClass, "getInstance", "(Ljava/lang/String;)Ljava/security/KeyStore;");
    jmethodID load = method(e, ksClass, "load", "(Ljava/io/InputStream;[C)V");
    jmethodID contains = method(e, ksClass, "containsAlias", "(Ljava/lang/String;)Z");
    jmethodID getKey = method(e, ksClass, "getKey", "(Ljava/lang/String;[C)Ljava/security/Key;");
    if (!get || !load || !contains || !getKey) return nullptr;
    jstring provider = text(e, "AndroidKeyStore");
    if (!provider) return nullptr;
    jstring alias = text(e, kAlias);
    if (!alias) return nullptr;
    jobject ks = e->CallStaticObjectMethod(ksClass, get, provider);
    if (!ok(e) || !ks) return nullptr;
    e->CallVoidMethod(ks, load, nullptr, nullptr);
    if (!ok(e)) return nullptr;
    bool present = e->CallBooleanMethod(ks, contains, alias);
    if (!ok(e)) return nullptr;
    jobject key = nullptr;
    if (present) {
        key = e->CallObjectMethod(ks, getKey, alias, nullptr);
        if (!ok(e)) return nullptr;
    } else if (create) {
        jclass builderClass = cls(e, "android/security/keystore/KeyGenParameterSpec$Builder");
        jclass generatorClass = cls(e, "javax/crypto/KeyGenerator");
        jclass stringClass = cls(e, "java/lang/String");
        jmethodID ctor = method(e, builderClass, "<init>", "(Ljava/lang/String;I)V");
        jmethodID block = method(e, builderClass, "setBlockModes", "([Ljava/lang/String;)Landroid/security/keystore/KeyGenParameterSpec$Builder;");
        jmethodID padding = method(e, builderClass, "setEncryptionPaddings", "([Ljava/lang/String;)Landroid/security/keystore/KeyGenParameterSpec$Builder;");
        jmethodID size = method(e, builderClass, "setKeySize", "(I)Landroid/security/keystore/KeyGenParameterSpec$Builder;");
        jmethodID auth = method(e, builderClass, "setUserAuthenticationRequired", "(Z)Landroid/security/keystore/KeyGenParameterSpec$Builder;");
        jmethodID build = method(e, builderClass, "build", "()Landroid/security/keystore/KeyGenParameterSpec;");
        jmethodID factory = staticMethod(e, generatorClass, "getInstance", "(Ljava/lang/String;Ljava/lang/String;)Ljavax/crypto/KeyGenerator;");
        jmethodID init = method(e, generatorClass, "init", "(Ljava/security/spec/AlgorithmParameterSpec;)V");
        jmethodID generate = method(e, generatorClass, "generateKey", "()Ljavax/crypto/SecretKey;");
        if (!ctor || !block || !padding || !size || !auth || !build || !factory || !init || !generate || !stringClass) return nullptr;
        jobject builder = e->NewObject(builderClass, ctor, alias, 3); // ENCRYPT | DECRYPT
        if (!ok(e) || !builder) return nullptr;
        jstring gcm = text(e, "GCM");
        if (!gcm) return nullptr;
        jobjectArray modes = e->NewObjectArray(1, stringClass, gcm);
        if (!ok(e) || !modes) return nullptr;
        jstring noPadding = text(e, "NoPadding");
        if (!noPadding) return nullptr;
        jobjectArray paddings = e->NewObjectArray(1, stringClass, noPadding);
        if (!ok(e) || !paddings) return nullptr;
        e->CallObjectMethod(builder, block, modes); if (!ok(e)) return nullptr;
        e->CallObjectMethod(builder, padding, paddings); if (!ok(e)) return nullptr;
        e->CallObjectMethod(builder, size, 256); if (!ok(e)) return nullptr;
        e->CallObjectMethod(builder, auth, JNI_FALSE); if (!ok(e)) return nullptr;
        jobject spec = e->CallObjectMethod(builder, build);
        if (!ok(e) || !spec) return nullptr;
        jstring aes = text(e, "AES");
        if (!aes) return nullptr;
        jobject generator = e->CallStaticObjectMethod(generatorClass, factory, aes, provider);
        if (!ok(e) || !generator) return nullptr;
        e->CallVoidMethod(generator, init, spec); if (!ok(e)) return nullptr;
        key = e->CallObjectMethod(generator, generate);
        if (!ok(e)) return nullptr;
    }
    if (!key) return nullptr;
    // Demand actual hardware protection, never infer it from ROM properties.
    jclass factoryClass = cls(e, "javax/crypto/SecretKeyFactory");
    jclass infoClass = cls(e, "android/security/keystore/KeyInfo");
    jmethodID factory = staticMethod(e, factoryClass, "getInstance", "(Ljava/lang/String;Ljava/lang/String;)Ljavax/crypto/SecretKeyFactory;");
    jmethodID spec = method(e, factoryClass, "getKeySpec", "(Ljavax/crypto/SecretKey;Ljava/lang/Class;)Ljava/security/spec/KeySpec;");
    jmethodID level = method(e, infoClass, "getSecurityLevel", "()I");
    jclass keyClass = cls(e, "java/security/Key");
    jmethodID encoded = method(e, keyClass, "getEncoded", "()[B");
    if (!factory || !spec || !level || !encoded) return nullptr;
    jstring aes = text(e, "AES");
    if (!aes) return nullptr;
    jobject f = e->CallStaticObjectMethod(factoryClass, factory, aes, provider);
    if (!ok(e) || !f) return nullptr;
    jobject info = e->CallObjectMethod(f, spec, key, infoClass);
    if (!ok(e) || !info) return nullptr;
    jint securityLevel = e->CallIntMethod(info, level);
    if (!ok(e) || (securityLevel != 1 && securityLevel != 2)) return nullptr;
    jobject raw = e->CallObjectMethod(key, encoded);
    if (!ok(e) || raw != nullptr) return nullptr;
    __android_log_print(ANDROID_LOG_INFO, kTag, "hardware_key_level=%d non_exportable=1", securityLevel);
    return key;
}
bool crypt(JNIEnv* e, jobject key, bool encrypt, unsigned char blob[64], unsigned char plain[32], bool* tagRejected = nullptr) {
    if (tagRejected) *tagRejected = false;
    if (!encrypt && memcmp(blob, "PKB1", 4) != 0) return false;
    jclass cipherClass = cls(e, "javax/crypto/Cipher");
    jmethodID factory = staticMethod(e, cipherClass, "getInstance", "(Ljava/lang/String;)Ljavax/crypto/Cipher;");
    jmethodID init = method(e, cipherClass, "init", "(ILjava/security/Key;)V");
    jmethodID initParams = method(e, cipherClass, "init", "(ILjava/security/Key;Ljava/security/spec/AlgorithmParameterSpec;)V");
    jmethodID aadMethod = method(e, cipherClass, "updateAAD", "([B)V");
    jmethodID finalMethod = method(e, cipherClass, "doFinal", "([B)[B");
    jmethodID ivMethod = method(e, cipherClass, "getIV", "()[B");
    if (!factory || !init || !initParams || !aadMethod || !finalMethod || !ivMethod) return false;
    jstring algorithm = text(e, "AES/GCM/NoPadding");
    if (!algorithm) return false;
    jobject cipher = e->CallStaticObjectMethod(cipherClass, factory, algorithm);
    if (!ok(e) || !cipher) return false;
    if (encrypt) {
        e->CallVoidMethod(cipher, init, 1, key);
    } else {
        jclass gcmClass = cls(e, "javax/crypto/spec/GCMParameterSpec");
        jmethodID ctor = method(e, gcmClass, "<init>", "(I[B)V");
        jbyteArray iv = bytes(e, blob + 4, 12);
        if (!ctor || !iv) return false;
        jobject params = e->NewObject(gcmClass, ctor, 128, iv);
        if (!ok(e) || !params) return false;
        e->CallVoidMethod(cipher, initParams, 2, key, params);
    }
    if (!ok(e)) return false;
    jbyteArray aad = bytes(e, reinterpret_cast<const unsigned char*>(kAad), sizeof(kAad)-1);
    jbyteArray input = encrypt ? bytes(e, plain, 32) : bytes(e, blob + 16, 48);
    if (!aad || !input) return false;
    e->CallVoidMethod(cipher, aadMethod, aad); if (!ok(e)) return false;
    auto output = static_cast<jbyteArray>(e->CallObjectMethod(cipher, finalMethod, input));
    bool success = !e->ExceptionCheck();
    if (!success) {
        jthrowable failure = e->ExceptionOccurred();
        e->ExceptionClear();
        jclass badTag = cls(e, "javax/crypto/AEADBadTagException");
        if (tagRejected && failure && badTag) *tagRejected = e->IsInstanceOf(failure, badTag);
        if (!tagRejected || !*tagRejected) {
            __android_log_write(ANDROID_LOG_WARN, kTag, "authenticated_crypto_operation_failed");
        }
    }
    if (encrypt) {
        const jbyte empty[32] = {};
        e->SetByteArrayRegion(input, 0, 32, empty);
    }
    if (!ok(e) || !success || !output || e->GetArrayLength(output) != (encrypt ? 48 : 32)) return false;
    if (encrypt) {
        auto iv = static_cast<jbyteArray>(e->CallObjectMethod(cipher, ivMethod));
        if (!ok(e) || !iv || e->GetArrayLength(iv) != 12) return false;
        memcpy(blob, "PKB1", 4);
        e->GetByteArrayRegion(iv, 0, 12, reinterpret_cast<jbyte*>(blob + 4));
        e->GetByteArrayRegion(output, 0, 48, reinterpret_cast<jbyte*>(blob + 16));
    } else {
        e->GetByteArrayRegion(output, 0, 32, reinterpret_cast<jbyte*>(plain));
        const jbyte empty[32] = {};
        e->SetByteArrayRegion(output, 0, 32, empty);
    }
    return ok(e);
}
bool privateRegular(int fd, off_t requiredSize = -1) {
    struct stat st{};
    return fstat(fd, &st) == 0 && S_ISREG(st.st_mode) && st.st_uid == kBluetoothUid &&
           (st.st_mode & 0777) == 0600 && st.st_nlink == 1 &&
           (requiredSize < 0 || st.st_size == requiredSize);
}
struct StoreLock {
    int directory = -1;
    int lock = -1;
    StoreLock() {
        pthread_mutex_lock(&gMutex);
        directory = open(kDirectory, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
        if (directory < 0) return;
        struct stat st{};
        if (fstat(directory, &st) != 0 || st.st_uid != kBluetoothUid) return;
        lock = openat(directory, kLockFile, O_RDWR | O_CREAT | O_NOFOLLOW | O_CLOEXEC, 0600);
        if (lock < 0 || !privateRegular(lock) || flock(lock, LOCK_EX) != 0) {
            if (lock >= 0) close(lock);
            lock = -1;
        }
    }
    ~StoreLock() {
        if (lock >= 0) { flock(lock, LOCK_UN); close(lock); }
        if (directory >= 0) close(directory);
        pthread_mutex_unlock(&gMutex);
    }
    bool valid() const { return directory >= 0 && lock >= 0; }
};
int readBlob(int directory, unsigned char blob[64]) {
    int fd = openat(directory, kFile, O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NONBLOCK);
    if (fd < 0) return -errno;
    if (!privateRegular(fd, 64)) { close(fd); return -EKEYREJECTED; }
    size_t done = 0;
    while (done < 64) {
        ssize_t n = read(fd, blob + done, 64 - done);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) { close(fd); return -EIO; }
        done += static_cast<size_t>(n);
    }
    close(fd);
    return memcmp(blob, "PKB1", 4) == 0 ? 0 : -EKEYREJECTED;
}
int writeBlob(int directory, const unsigned char blob[64]) {
    int fd = openat(directory, kTemporary, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (fd < 0 && errno == EEXIST) {
        // No key rotation is allowed, and success is acknowledged only after
        // rename + directory fsync. Thus a reserved pending file left by a
        // power cut was never acknowledged as the durable store. Delete only
        // this adapter's bounded, private, singly linked regular pending file.
        int stale = openat(directory, kTemporary, O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NONBLOCK);
        struct stat st{};
        bool ownPending = stale >= 0 && privateRegular(stale) && fstat(stale, &st) == 0 && st.st_size <= 64;
        if (stale >= 0) close(stale);
        if (!ownPending) return -EKEYREJECTED;
        if (unlinkat(directory, kTemporary, 0) != 0 || fsync(directory) != 0) return -EIO;
        fd = openat(directory, kTemporary, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    }
    if (fd < 0) return -errno;
    int status = -EIO;
    size_t done = 0;
    if (privateRegular(fd)) {
        while (done < 64) {
            ssize_t n = write(fd, blob + done, 64 - done);
            if (n < 0 && errno == EINTR) continue;
            if (n <= 0) break;
            done += static_cast<size_t>(n);
        }
        if (done == 64 && fsync(fd) == 0) status = 0;
    }
    if (close(fd) != 0) status = -EIO;
    if (status == 0 && renameat(directory, kTemporary, directory, kFile) != 0) status = -errno;
    if (status == 0 && fsync(directory) != 0) status = -errno;
    if (status != 0) unlinkat(directory, kTemporary, 0); // Only the file created by this invocation.
    return status;
}
int syncStoredBlob(int directory) {
    int fd = openat(directory, kFile, O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NONBLOCK);
    if (fd < 0) return -errno;
    int status = !privateRegular(fd, 64) ? -EKEYREJECTED : (fsync(fd) == 0 ? 0 : -errno);
    if (close(fd) != 0 && status == 0) status = -EIO;
    if (status == 0 && fsync(directory) != 0) status = -errno;
    return status;
}
}

class __attribute__((visibility("default"))) BtKeyStorage {
public:
    static BtKeyStorage* getInstance();
    static void freeInstance();
    int read(int slot, char* output, int* length);
    int write(int slot, char* input, int length);
};
BtKeyStorage* BtKeyStorage::getInstance() {
    static BtKeyStorage instance;
    return getuid() == kBluetoothUid && currentVm() ? &instance : nullptr;
}
void BtKeyStorage::freeInstance() {} // The stateless singleton owns no JNI refs.
int BtKeyStorage::read(int slot, char* output, int* length) {
    if (getuid() != kBluetoothUid || slot != 2 || !output || !length) return -EINVAL;
    *length = 0; // Existing caller ABI uses this as an output length, not capacity.
    StoreLock lock;
    if (!lock.valid()) return -EACCES;
    unsigned char blob[64]{}, plain[32]{};
    int status = readBlob(lock.directory, blob);
    if (status != 0) return status;
    JavaScope java;
    if (!java.e) return -ENODEV;
    jobject key = secretKey(java.e, false);
    if (!key || !crypt(java.e, key, false, blob, plain)) { zero(plain, 32); return -EKEYREJECTED; }
    int synced = syncStoredBlob(lock.directory);
    if (synced != 0) { zero(plain, 32); return synced; }
    memcpy(output, plain, 32);
    zero(plain, 32);
    *length = 32;
    __android_log_write(ANDROID_LOG_INFO, kTag, "authenticated_keyiv_read=1");
    return 0;
}
int BtKeyStorage::write(int slot, char* input, int length) {
    if (getuid() != kBluetoothUid || slot != 2 || !input || length != 32) return -EINVAL;
    StoreLock lock;
    if (!lock.valid()) return -EACCES;
    JavaScope java;
    if (!java.e) return -ENODEV;
    unsigned char blob[64]{}, plain[32]{};
    int existing = readBlob(lock.directory, blob);
    if (existing != 0 && existing != -ENOENT) return existing;
    // Never rotate or overwrite an existing durable key on a read/provider error.
    jobject key = secretKey(java.e, existing == -ENOENT);
    if (!key) return -ENOKEY;
    if (existing == 0) {
        if (!crypt(java.e, key, false, blob, plain)) { zero(plain, 32); return -EKEYREJECTED; }
        unsigned char different = 0;
        for (int i = 0; i < 32; ++i) different |= plain[i] ^ static_cast<unsigned char>(input[i]);
        zero(plain, 32);
        return different ? -EEXIST : syncStoredBlob(lock.directory);
    }
    memcpy(plain, input, 32);
    bool encrypted = crypt(java.e, key, true, blob, plain);
    zero(plain, 32);
    if (!encrypted) return -EIO;
    int status = writeBlob(lock.directory, blob);
    if (status != 0) return status;
    unsigned char saved[64]{}, recovered[32]{};
    if (readBlob(lock.directory, saved) != 0 || !crypt(java.e, key, false, saved, recovered)) {
        zero(recovered, 32); return -EKEYREJECTED;
    }
    unsigned char different = 0;
    for (int i = 0; i < 32; ++i) different |= recovered[i] ^ static_cast<unsigned char>(input[i]);
    zero(recovered, 32);
    if (different) return -EKEYREJECTED;
    // Verify authenticated encryption's fail-closed path with an in-memory
    // modified ciphertext. This never changes the real stored blob.
    saved[63] ^= 1;
    bool rejectedTag = false;
    bool acceptedTamper = crypt(java.e, key, false, saved, recovered, &rejectedTag);
    zero(recovered, 32);
    if (acceptedTamper || !rejectedTag) return -EKEYREJECTED;
    __android_log_write(ANDROID_LOG_INFO, kTag, "durable_wrapped_keyiv_write=1 tamper_rejected=1");
    return 0;
}
