#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Win7 兼容补丁（内容替换式，不依赖行号）—— 用于 PrismML llama.cpp fork。

为什么不用 git apply patch：
  v1.0.0 的 httplib 是 0x004200，PrismML fork(b12220) 是 0x003e00
  （b10709 曾用 0x003501），行号/content 上下文不同，原 patch 会 hunk failed。
  本脚本按【函数签名文本】精确替换，只要这三个 Win8+ API 调用文本不变
  （已在 b12220 逐字核对一致），就能套用。

替换内容：
  1. httplib.cpp: CreateFile2            -> CreateFileW
  2. httplib.cpp: CreateFileMappingFromApp -> CreateFileMappingW
  3. httplib.cpp: MapViewOfFileFromApp   -> MapViewOfFile
  4. httplib.h:   #if defined(_WIN32_WINNT) && _WIN32_WINNT < 0x0A00
                  -> #if 0 && defined(_WIN32_WINNT) && _WIN32_WINNT < 0x0A00
                  （跳过 "doesn't support Windows 8 or lower" 编译错误）

用法：python win7-prism-patch.py <源码目录>
"""

import sys
import os
import io

CPP = os.path.join("vendor", "cpp-httplib", "httplib.cpp")
HPP = os.path.join("vendor", "cpp-httplib", "httplib.h")

# 每项：(说明, 原文, 替换文, 是否必须)
CPP_RULES = [
    (
        "CreateFile2 -> CreateFileW",
        "::CreateFile2(wpath.c_str(), GENERIC_READ,\n"
        "                    FILE_SHARE_READ | FILE_SHARE_WRITE, OPEN_EXISTING, NULL)",
        "::CreateFileW(wpath.c_str(), GENERIC_READ, /* Win7 compat */\n"
        "                    FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING,\n"
        "                    FILE_ATTRIBUTE_NORMAL, NULL)",
        True,
    ),
    (
        "CreateFileMappingFromApp -> CreateFileMappingW",
        "::CreateFileMappingFromApp(hFile_, NULL, PAGE_READONLY, size_, NULL)",
        "::CreateFileMappingW(hFile_, NULL, PAGE_READONLY, 0, 0, NULL) /* Win7 compat */",
        True,
    ),
    (
        "MapViewOfFileFromApp -> MapViewOfFile",
        "::MapViewOfFileFromApp(hMapping_, FILE_MAP_READ, 0, 0)",
        "::MapViewOfFile(hMapping_, FILE_MAP_READ, 0, 0, 0) /* Win7 compat */",
        True,
    ),
]

HPP_RULES = [
    (
        "disable cpp-httplib Win8+ minimum check",
        "#if defined(_WIN32_WINNT) && _WIN32_WINNT < 0x0A00",
        "#if 0 && defined(_WIN32_WINNT) && _WIN32_WINNT < 0x0A00 /* Win7 compat */",
        True,
    ),
]


def patch_file(path, rules):
    if not os.path.isfile(path):
        print("MISSING FILE: %s" % path)
        return False
    with io.open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        text = f.read()
    ok = True
    for desc, old, new, required in rules:
        n = text.count(old)
        if n == 0:
            # 已打过补丁（含 'Win7 compat' 标记）视为成功；否则失败
            if "Win7 compat" in new and ("Win7 compat" in text):
                print("  SKIP (already patched): %s" % desc)
                continue
            print("  ERROR: pattern not found: %s" % desc)
            if required:
                ok = False
            continue
        if n > 1:
            print("  WARN: pattern appears %d times: %s (replacing all)" % (n, desc))
        text = text.replace(old, new)
        print("  OK: %s (%d)" % (desc, n))
    if ok:
        with io.open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)
        print("  WROTE: %s" % path)
    return ok


def main():
    if len(sys.argv) != 2:
        print("usage: python win7-prism-patch.py <source_dir>")
        sys.exit(2)
    root = sys.argv[1]
    cpp_path = os.path.join(root, CPP)
    hpp_path = os.path.join(root, HPP)
    print("=== Win7 content patch for PrismML fork ===")
    a = patch_file(cpp_path, CPP_RULES)
    b = patch_file(hpp_path, HPP_RULES)
    if not (a and b):
        print("FAILED: Win7 patch did not apply cleanly.")
        sys.exit(1)
    # 落地验证
    with io.open(cpp_path, "r", encoding="utf-8", errors="surrogateescape") as f:
        cpp_text = f.read()
    with io.open(hpp_path, "r", encoding="utf-8", errors="surrogateescape") as f:
        hpp_text = f.read()
    for bad in ("CreateFile2(", "CreateFileMappingFromApp(", "MapViewOfFileFromApp("):
        if bad in cpp_text:
            print("VERIFY FAILED: still contains %s" % bad)
            sys.exit(1)
    if "#if defined(_WIN32_WINNT) && _WIN32_WINNT < 0x0A00" in hpp_text:
        print("VERIFY FAILED: httplib.h Win8+ check still active")
        sys.exit(1)
    print("=== Win7 patch applied and verified OK ===")


if __name__ == "__main__":
    main()
