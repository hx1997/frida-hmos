export OHOS_SDK=/home/neo/hmos-sdk/sdk/default/openharmony
export CC="${OHOS_SDK}/native/llvm/bin/clang --target=aarch64-linux-ohos"
export CXX="${OHOS_SDK}/native/llvm/bin/clang++ --target=aarch64-linux-ohos"
export AS=${OHOS_SDK}/native/llvm/bin/llvm-as
export AR=${OHOS_SDK}/native/llvm/bin/llvm-ar
export LD=${OHOS_SDK}/native/llvm/bin/ld.lld
export RANLIB=${OHOS_SDK}/native/llvm/bin/llvm-ranlib
export STRIP=${OHOS_SDK}/native/llvm/bin/llvm-strip
export NM=${OHOS_SDK}/native/llvm/bin/llvm-nm
export OBJCOPY=${OHOS_SDK}/native/llvm/bin/llvm-objcopy
export OBJDUMP=${OHOS_SDK}/native/llvm/bin/llvm-objdump
export READELF=${OHOS_SDK}/native/llvm/bin/llvm-readelf
export CFLAGS="-fPIC -D__MUSL__=1"
export CXXFLAGS="-fPIC -D__MUSL__=1"
