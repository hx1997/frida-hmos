export OHOS_SDK=/home/neo/hmos-sdk/sdk/default/openharmony
export OHOS_ARCH=${OHOS_ARCH:-aarch64}
case "$OHOS_ARCH" in
  aarch64) OHOS_MARCH="-march=armv8-a" ;;
  x86_64)  OHOS_MARCH="" ;;
  arm)     OHOS_MARCH="-march=armv7-a" ;;
  *) echo "unsupported OHOS_ARCH: $OHOS_ARCH" >&2; return 1 2>/dev/null || exit 1 ;;
esac
export CC="${OHOS_SDK}/native/llvm/bin/clang --target=${OHOS_ARCH}-linux-ohos ${OHOS_MARCH}"
export CXX="${OHOS_SDK}/native/llvm/bin/clang++ --target=${OHOS_ARCH}-linux-ohos ${OHOS_MARCH}"
export AS=${OHOS_SDK}/native/llvm/bin/llvm-as
export AR=${OHOS_SDK}/native/llvm/bin/llvm-ar
export LD=${OHOS_SDK}/native/llvm/bin/ld.lld
export RANLIB=${OHOS_SDK}/native/llvm/bin/llvm-ranlib
export STRIP=${OHOS_SDK}/native/llvm/bin/llvm-strip
export NM=${OHOS_SDK}/native/llvm/bin/llvm-nm
export OBJCOPY=${OHOS_SDK}/native/llvm/bin/llvm-objcopy
export OBJDUMP=${OHOS_SDK}/native/llvm/bin/llvm-objdump
export READELF=${OHOS_SDK}/native/llvm/bin/llvm-readelf
export CFLAGS="-fPIC -D__MUSL__=1 ${OHOS_MARCH}"
export CXXFLAGS="-fPIC -D__MUSL__=1 ${OHOS_MARCH}"
