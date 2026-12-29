# Fixes in the JavaScript engine

Tsumugi's engine is WebKit's public source `WebKit-7618.3.11.13.3` with these later changes. The first column links to the change in WebKit's repository, and the third has the number in [WebKit's bug tracker](https://bugs.webkit.org). Many changes were adapted to the older code. A CVE is only given where Apple's security notes name the bug.

The list has every bug from Apple's notes up to iOS 27.3.1 that was found in this source, and other changes that repair memory or type errors. WebKit has changed a lot more since then, and some of that may matter for security too.

## For every JIT setting

| Change | Date | Bug | CVE | What it does |
| --- | --- | --- | --- | --- |
| [0bae25297c7c](https://github.com/WebKit/WebKit/commit/0bae25297c7c) | 2024-09-17 | 276829 |  | Prevent size overflow in StringView::append |
| [523c0f2a6846](https://github.com/WebKit/WebKit/commit/523c0f2a6846) | 2024-10-30 | 277596 |  | Guard against constructing Strings with a length greater than MaxLength from a StringBuffer. |
| [03a094cce550](https://github.com/WebKit/WebKit/commit/03a094cce550) | 2024-12-18 | 282865 |  | LockAlgorithm::unlockFast is too fast |
| [0d784010f50e](https://github.com/WebKit/WebKit/commit/0d784010f50e) | 2024-12-18 | 281675 |  | Potential unsigned integer underflow in JSC::FunctionAllowlist::FunctionAllowlist constructor |
| [4036cbb6b4f0](https://github.com/WebKit/WebKit/commit/4036cbb6b4f0) | 2025-04-03 | 286315 |  | Removing zero-count repeats of a forward reference should remove the associated m\_forwardReferencesInLookbehind entry |
| [a12f52cb55e9](https://github.com/WebKit/WebKit/commit/a12f52cb55e9) | 2025-04-03 | 285876 |  | Fix incorrect OOB condition for resizable ArrayBuffer in C++ wrapper code |
| [edcbf4c6ddc6](https://github.com/WebKit/WebKit/commit/edcbf4c6ddc6) | 2025-04-03 | 286325 |  | enumerator\_put\_by\_val should respect ReadOnly |
| [cd0bb027e8f3](https://github.com/WebKit/WebKit/commit/cd0bb027e8f3) | 2025-04-04 | 286835 |  | ASAN\_TRAP \| JSArrayBufferView::ConstructionContext::ConstructionContext; JSC::JSGenericTypedArrayView::create; JSC::GenericTypedArrayView::wrapImpl |
| [a3cc951fd026](https://github.com/WebKit/WebKit/commit/a3cc951fd026) | 2025-04-09 | 286691 |  | ASAN\_TRAP \| Yarr::Interpreter::matchDisjunction; Yarr::Interpreter::interpret; JSC::Yarr::interpret |
| [51dd0b53e43d](https://github.com/WebKit/WebKit/commit/51dd0b53e43d) | 2025-04-11 | 287185 |  | Allow YarrParser delegates to terminate the parser upon reaching an error |
| [83ab558246f2](https://github.com/WebKit/WebKit/commit/83ab558246f2) | 2025-08-08 | 291747 |  | ASSERTION FAILED: Unexpected exception observed on thread Thread |
| [8857f57673cd](https://github.com/WebKit/WebKit/commit/8857f57673cd) | 2025-08-08 | 293970 |  | addPropertyWithoutTransition doesn't call setContainsReadOnlyProperties |
| [ea77bc796c06](https://github.com/WebKit/WebKit/commit/ea77bc796c06) | 2025-08-08 | 292305 |  | [e72bdd394922cc4a] ASAN\_ILL \| Yarr::YarrPatternConstructor::quantifyAtom; Yarr::Parser::parseTokens; JSC::Yarr::parse |
| [28203b3714e5](https://github.com/WebKit/WebKit/commit/28203b3714e5) | 2025-08-14 | 294681 |  | Removing zero-quantified terms from m\_forwardReferencesInLookbehind should compare term |
| [2f0cc5324e75](https://github.com/WebKit/WebKit/commit/2f0cc5324e75) | 2025-08-14 | 293578 |  | ASSERTION FAILED: !(attributes & (PropertyAttribute::Accessor \| PropertyAttribute::CustomAccessor \| PropertyAttribute::ReadOnly)) |
| [c3811ccef959](https://github.com/WebKit/WebKit/commit/c3811ccef959) | 2025-08-20 | 292888 | CVE-2025-43227 | Block connections to port 0 |
| [12a1f8fc725c](https://github.com/WebKit/WebKit/commit/12a1f8fc725c) | 2025-11-12 | 299499 |  | Creating ArrayStorage should DeferTerminationForAWhile during setup |
| [7a45348e0e20](https://github.com/WebKit/WebKit/commit/7a45348e0e20) | 2025-11-18 | 298232 | CVE-2025-43429 | Limit JSString length during Unicode operations to 1G characters |
| [39a5ac271398](https://github.com/WebKit/WebKit/commit/39a5ac271398) | 2025-12-12 | 301940 | CVE-2025-43531 | [libpas] fix lock-free reads of the medium directory tuple table |
| [ad4544045d66](https://github.com/WebKit/WebKit/commit/ad4544045d66) | 2025-12-17 | 301371 | CVE-2025-43501 | [WTF] Check size in WTF::HashTable::expand |
| [672cdd38781c](https://github.com/WebKit/WebKit/commit/672cdd38781c) | 2026-03-02 | 303357 | CVE-2026-20608 | Don't set attributes on private fields when sealing/freezing |
| [0c60c77c0c3d](https://github.com/WebKit/WebKit/commit/0c60c77c0c3d) | 2026-03-05 |  |  | Don't attempt to copy nonexistent inline storage in fast object cloning |
| [2a07f263519f](https://github.com/WebKit/WebKit/commit/2a07f263519f) | 2026-03-05 | 304973 |  | LLInt arity fix needs to be done against sp |
| [9654ed7d9e3d](https://github.com/WebKit/WebKit/commit/9654ed7d9e3d) | 2026-03-26 | 310457 | CVE-2026-84635 | TypedArray `[[Set]]` should check receiver before writing to typed array |
| [3b05441afa50](https://github.com/WebKit/WebKit/commit/3b05441afa50) | 2026-04-17 | 305884 |  | Upgrade vector.grow() assert to release assert |
| [72272dcc4feb](https://github.com/WebKit/WebKit/commit/72272dcc4feb) | 2026-05-19 | 315082 | CVE-2026-64757 | ScopedArgumentsTable ScopeOffset buffer should allocate from fastMalloc |
| [dcf25ed3c992](https://github.com/WebKit/WebKit/commit/dcf25ed3c992) | 2026-05-21 | 309405 |  | Make RegExp::byteCodeCompileIfNecessary threadsafe |
| [5099a4a8958e](https://github.com/WebKit/WebKit/commit/5099a4a8958e) | 2026-05-26 | 309185 |  | Incorrect loop condition in ClonedArguments::copyToArguments with non-zero offset |
| [799e388d2eb5](https://github.com/WebKit/WebKit/commit/799e388d2eb5) | 2026-05-27 | 309843 |  | ExpressionInfo::Encoder::adjustInstPC should take an index instead of a pointer |
| [aed1fddc0be2](https://github.com/WebKit/WebKit/commit/aed1fddc0be2) | 2026-05-29 | 311431 |  | JSLock m\_hasOwnerThread has concurrency issue |
| [c8525868de35](https://github.com/WebKit/WebKit/commit/c8525868de35) | 2026-05-29 | 309861 | CVE-2026-28902 | Use span's length in genericTypedArrayViewProtoFuncSortImpl |
| [7663d811d06c](https://github.com/WebKit/WebKit/commit/7663d811d06c) | 2026-05-31 | 309601 | CVE-2026-28904 | Make RegExp tolerant against excessive stress |
| [1cdc540e6ebe](https://github.com/WebKit/WebKit/commit/1cdc540e6ebe) | 2026-06-02 | 310139 |  | Fix baseline write barrier handling in OpDelBy{Id,Val} |
| [e5368156542a](https://github.com/WebKit/WebKit/commit/e5368156542a) | 2026-06-11 | 308707 | CVE-2026-28847 | YARR RegularExpression heap overflow - duplicate named capture groups |
| [055680a255b7](https://github.com/WebKit/WebKit/commit/055680a255b7) | 2026-06-16 | 310293 |  | Track customSlotBase for CustomAccessorGetter/CustomAccessorSetter |
| [0012e6118d87](https://github.com/WebKit/WebKit/commit/0012e6118d87) | 2026-06-30 | 314589 |  | Add size limit to Yarr generated code |
| [140ce5b5c1ce](https://github.com/WebKit/WebKit/commit/140ce5b5c1ce) | 2026-06-30 | 312405 |  | Missing codeBlock->m\_lock in repatchGetBySlowPathCall |
| [336c35e2c17c](https://github.com/WebKit/WebKit/commit/336c35e2c17c) | 2026-06-30 | 312487 |  | Stale structure bit in SlowPutArrayStorage |
| [736ce62a5254](https://github.com/WebKit/WebKit/commit/736ce62a5254) | 2026-06-30 | 314438 |  | Disallow defining private names on WasmGC objects |
| [7a9d14998def](https://github.com/WebKit/WebKit/commit/7a9d14998def) | 2026-06-30 | 312513 |  | TypedArray.from() Out-of-Bounds Read via Resizable ArrayBuffer resize/transfer in mapFn callback. |
| [449c42b27f30](https://github.com/WebKit/WebKit/commit/449c42b27f30) | 2026-07-01 | 312525 |  | ExpressionInfo::Encoder computes the offset to Extension Islands incorrectly. |
| [82b692fc69fc](https://github.com/WebKit/WebKit/commit/82b692fc69fc) | 2026-07-01 | 314829 |  | [libpas] Fix race in pas\_segregated\_heap\_medium\_size\_directory\_for\_index |
| [c98a8ac74694](https://github.com/WebKit/WebKit/commit/c98a8ac74694) | 2026-07-01 | 312610 |  | Override isValid() on AdaptiveValuePropertyInlineCacheClearingWatchpoint |
| [f9e6d8b3c7e6](https://github.com/WebKit/WebKit/commit/f9e6d8b3c7e6) | 2026-07-02 | 314002 |  | getByIdMegamorphic needs a throw scope |
| [7711916200dd](https://github.com/WebKit/WebKit/commit/7711916200dd) | 2026-08-22 | 315213 |  | NodeMustGenerate incorrectly cleared on CheckOverflow ArithAdd/ArithSub in DFGFixupPhase Inc/Dec handler |
| [97df94ead028](https://github.com/WebKit/WebKit/commit/97df94ead028) | 2026-08-23 | 317632 | CVE-2026-64784 | Handle overflows in UnlinkedMetadataTable::finalize(). |
| [33876268a1c6](https://github.com/WebKit/WebKit/commit/33876268a1c6) | 2026-08-25 | 314836 |  | [JavaScriptCore] Absence PropertyCondition does not consult non-reified static property tables |
| [7920db18a51b](https://github.com/WebKit/WebKit/commit/7920db18a51b) | 2026-08-25 | 317142 | CVE-2026-65337 | Do not attempt to link a CallLinkInfo after handleHostCall |
| [8f069ce3b3ce](https://github.com/WebKit/WebKit/commit/8f069ce3b3ce) | 2026-09-01 | 316996 | CVE-2026-65340 | YarrJIT non-BMP backtrack trampoline (L>F branch) does not add firstCharacterAdditionalReadSize to index, returns start > end |
| [d5531cc083bc](https://github.com/WebKit/WebKit/commit/d5531cc083bc) | 2026-09-04 | 316723 | CVE-2026-65335 | Validate RegExps in DFG strength reduction phase |
| [e6507c8f6aa8](https://github.com/WebKit/WebKit/commit/e6507c8f6aa8) | 2026-09-04 | 313499 |  | Pre-invalidate captured-variable WatchpointSets in generator and async function bodies |
| [2a24a9aa7c6b](https://github.com/WebKit/WebKit/commit/2a24a9aa7c6b) | 2026-09-18 | 319684 |  | OpaqueJSClass should retain/release the parent JSClassRef when provided |
| [838aedbe7975](https://github.com/WebKit/WebKit/commit/838aedbe7975) | 2026-10-28 | 323478 |  | FinalizationRegistry keeps a dangling unregister-token key after the token is collected |
| [afbd43f3395b](https://github.com/WebKit/WebKit/commit/afbd43f3395b) | 2026-10-29 | 321608 |  | Stale property inline cache watchpoints can outlive their referenced cells after CodeBlock::jettison() |
| [bee80115a0c1](https://github.com/WebKit/WebKit/commit/bee80115a0c1) | 2026-10-31 | 323227 | CVE-2026-112653 | Defer GC while operationNewArrayBuffer switches to slow-put array storage |
| [a1d6dc884c56](https://github.com/WebKit/WebKit/commit/a1d6dc884c56) | 2026-11-01 | 321443 |  | ARM64Assembler::canEmitJump should match the emitter it guards |
| [b91ba3526172](https://github.com/WebKit/WebKit/commit/b91ba3526172) | 2026-12-16 | 327593 | CVE-2026-145407 | Reject bytecode streams too large for BytecodeIndex to address |
| [8e8d0f676d94](https://github.com/WebKit/WebKit/commit/8e8d0f676d94) | 2026-12-17 | 327865 | CVE-2026-132528 | Race between Structure::pin() and concurrent GetByStatus structure walk |
| [ac1cb949762e](https://github.com/WebKit/WebKit/commit/ac1cb949762e) | 2026-12-17 | 327595 | CVE-2026-145404 | Keep object check when constant folding Object.keys/Reflect.ownKeys |
| [07363e6a2df2](https://github.com/WebKit/WebKit/commit/07363e6a2df2) | 2026-12-18 | 327469 |  | Provide undefined `this` value when bare calls target global lexical bindings |
| [f0ffe5e759db](https://github.com/WebKit/WebKit/commit/f0ffe5e759db) | 2026-12-19 | 327477 |  | Property slot byte displacements must fit in int32 |
| [f3acff8910f3](https://github.com/WebKit/WebKit/commit/f3acff8910f3) | 2026-12-21 | 328019 | CVE-2026-132517 | Pre-invalidate captured-variable WatchpointSets in async module bodies |

## For the full JIT

| Change | Date | Bug | CVE | What it does |
| --- | --- | --- | --- | --- |
| [16d97628d37c](https://github.com/WebKit/WebKit/commit/16d97628d37c) | 2024-11-07 | 278427 |  | Should preserve the index in compileHasIndexedProperty if needed |
| [ade1f961a450](https://github.com/WebKit/WebKit/commit/ade1f961a450) | 2025-04-03 | 286145 |  | GetById constant folding should use the results of AI |
| [270e6902426e](https://github.com/WebKit/WebKit/commit/270e6902426e) | 2025-04-09 | 287791 |  | Instruction movaps access unaligned memory in JavaScriptCore operationHasEnumerableIndexedProperty |
| [98e442e1a20e](https://github.com/WebKit/WebKit/commit/98e442e1a20e) | 2025-08-08 | 295317 |  | Fix lowerStackArgs handling of moves between spill slots and large frames |
| [78b31d59089f](https://github.com/WebKit/WebKit/commit/78b31d59089f) | 2025-11-11 | 298126 | CVE-2025-43440 | DFG Constant Folding should ignore results of blocks which CFA has marked unreachable |
| [b21a503b579a](https://github.com/WebKit/WebKit/commit/b21a503b579a) | 2025-12-17 | 302502 | CVE-2025-43529 | StoreBarrierInsertionPhase's escape should mark all transitively incoming values to phi |
| [12ef604ef990](https://github.com/WebKit/WebKit/commit/12ef604ef990) | 2026-03-20 | 302560 |  | Distinguish named and numbered backreferences in Yarr |
| [87b4375777a3](https://github.com/WebKit/WebKit/commit/87b4375777a3) | 2026-05-22 | 309599 |  | Scan OSR exits' ScratchBuffers |
| [fa0214fe9a50](https://github.com/WebKit/WebKit/commit/fa0214fe9a50) | 2026-05-27 | 310303 | CVE-2026-28903 | Fix AirFixObviousSpills modeling of early defs |
| [4e802a14cac6](https://github.com/WebKit/WebKit/commit/4e802a14cac6) | 2026-05-28 | 309930 |  | Don't advance bytecode when reifying inline frames at a checkpoint |
| [c7fe05eb98f6](https://github.com/WebKit/WebKit/commit/c7fe05eb98f6) | 2026-06-12 | 311663 |  | ToBoolean/TypeOfIsUndefined/TypeOfIsFunction/TypeOf/CompareEq def value in DFGClobberize doesn't depend on node's origin.semantic |
| [13bfbf94f49e](https://github.com/WebKit/WebKit/commit/13bfbf94f49e) | 2026-06-29 | 312781 | CVE-2026-43663 | Use-after-free after Wasm memory grow via stale pointer folded by DFGConstantFoldingPhase |
| [2620d0dbd518](https://github.com/WebKit/WebKit/commit/2620d0dbd518) | 2026-06-30 | 314747 |  | Insert barrier for MultiPutByOffset when it can reallocate storage |
| [bd5f1e5b17d9](https://github.com/WebKit/WebKit/commit/bd5f1e5b17d9) | 2026-06-30 | 312415 |  | YarrJIT negativeOffsetIndexedAddress discards adjusted base register |
| [c3ca56b3af80](https://github.com/WebKit/WebKit/commit/c3ca56b3af80) | 2026-06-30 | 314850 |  | DFGArgumentsEliminationPhase removeViaKill should reset node scan index between InlineCallFrames |
| [a02f99629f76](https://github.com/WebKit/WebKit/commit/a02f99629f76) | 2026-08-13 | 314579 |  | FTL OSR exit: handle DataFormatStorage in reboxAccordingToFormat |
| [8283d4f1273a](https://github.com/WebKit/WebKit/commit/8283d4f1273a) | 2026-08-23 | 319112 |  | DFG Uint32Array load should consider about Int32 speculation path |
| [03a07e420089](https://github.com/WebKit/WebKit/commit/03a07e420089) | 2026-08-24 | 317611 | CVE-2026-65331 | Pin upstream checks that DFG IRO range proofs rely on |
| [1d5c10e2f9c8](https://github.com/WebKit/WebKit/commit/1d5c10e2f9c8) | 2026-08-24 | 316347 | CVE-2026-64715 | Fix B3 ReduceStrength Select specialization when a Check appears between the Select and triggering Check |
| [7d867192b7ab](https://github.com/WebKit/WebKit/commit/7d867192b7ab) | 2026-08-24 | 317603 | CVE-2026-65333 | Fix BackwardsGraph for loops with multiple back-edge sources |
| [26aa84fcd527](https://github.com/WebKit/WebKit/commit/26aa84fcd527) | 2026-08-28 | 318348 | CVE-2026-65338 | OSR Availability Fails to Invalidate Local Recoveries Across LoadVarargs |
| [aa07769ee575](https://github.com/WebKit/WebKit/commit/aa07769ee575) | 2026-09-02 | 315674 |  | Fix Object Allocation Sinking closure rule for allocations within inlined closure-call and varargs frames |
| [cd30bb7e410f](https://github.com/WebKit/WebKit/commit/cd30bb7e410f) | 2026-09-02 | 317570 |  | ObjectCreate folding should emit checks |
| [4dcc426f8306](https://github.com/WebKit/WebKit/commit/4dcc426f8306) | 2026-09-21 | 319842 |  | Check for interference when moving CAS to Branch in Air |
| [0939b4df1baf](https://github.com/WebKit/WebKit/commit/0939b4df1baf) | 2026-10-28 | 321463 |  | HasIndexedProperty is only safe for arrays |
| [28c6a7baed34](https://github.com/WebKit/WebKit/commit/28c6a7baed34) | 2026-10-28 | 325060 |  | Misplaced mutatorFence in DFG compileNewArray and compileMaterializeNewObject |
| [410ce8dc412f](https://github.com/WebKit/WebKit/commit/410ce8dc412f) | 2026-10-29 | 318331 | CVE-2026-86986 | UAF of JIT code: DFG/FTL DirectTailCall to a host function leaves the caller's CodeBlock unrooted during the call |
| [41a3299b7049](https://github.com/WebKit/WebKit/commit/41a3299b7049) | 2026-10-30 | 322839 |  | IRO's ArithAbs transform can pin freed range bound proofs |
| [6543b0c4dc51](https://github.com/WebKit/WebKit/commit/6543b0c4dc51) | 2026-10-30 | 322466 |  | Object allocation sinking's InlineCallFrame guard must consider the whole inline stack |
| [c1c0965989e6](https://github.com/WebKit/WebKit/commit/c1c0965989e6) | 2026-10-30 | 321515 |  | ConstantFoldingPhase's by-val to by-id conversions should preserve the property edge's check |
| [31261e987789](https://github.com/WebKit/WebKit/commit/31261e987789) | 2026-11-01 | 324155 |  | Missing mutatorFence in four DFG/FTL array allocation lowerings |
| [7f7e759a49d5](https://github.com/WebKit/WebKit/commit/7f7e759a49d5) | 2026-11-03 | 324584 |  | Spread iteration elimination needs to be proved on the concrete Realms |
| [c57b5cead747](https://github.com/WebKit/WebKit/commit/c57b5cead747) | 2026-11-03 | 323239 |  | FTL GetByVal inline caches must declare the FP macro scratch as clobbered |
| [74863b216ef5](https://github.com/WebKit/WebKit/commit/74863b216ef5) | 2026-11-13 | 323927 |  | Don't elide store barriers on NewTypedArray and NewTypedArrayBuffer results |
| [ade2a7689914](https://github.com/WebKit/WebKit/commit/ade2a7689914) | 2026-12-17 | 327879 | CVE-2026-132522 | Remove an incomplete size quota enforcement. |
| [e018f67a7d8c](https://github.com/WebKit/WebKit/commit/e018f67a7d8c) | 2026-12-17 | 328108 | CVE-2026-132519 | Fix FTL for-in by-val on dictionaries that gain out-of-line properties |
| [a00dca5a8b25](https://github.com/WebKit/WebKit/commit/a00dca5a8b25) | 2026-12-18 | 327016 |  | Cross realm instanceof may wrongly deduplicate in DFGClobberize |

## For WebAssembly

The change for CVE-2026-132518 was written for this source, because Apple's builds on newer code.

| Change | Date | Bug | CVE | What it does |
| --- | --- | --- | --- | --- |
| [2f5a0e40ca69](https://github.com/WebKit/WebKit/commit/2f5a0e40ca69) | 2024-08-07 | 276097 |  | ref.as\_non\_null does not validate argument type |
| [008603f751fa](https://github.com/WebKit/WebKit/commit/008603f751fa) | 2025-01-08 | 282825 |  | Aborted in JSC::Wasm::BBQJITImpl::BBQJIT::bind |
| [1e419fbe0c7a](https://github.com/WebKit/WebKit/commit/1e419fbe0c7a) | 2025-11-11 | 298129 |  | OMG Wasm memory access should emit a full 64-bit immediate |
| [58ba53ce85b1](https://github.com/WebKit/WebKit/commit/58ba53ce85b1) | 2025-11-12 | 299331 |  | Fix Wasm global V128 parsing |
| [7a01f6cdef7a](https://github.com/WebKit/WebKit/commit/7a01f6cdef7a) | 2025-11-12 | 299491 |  | FunctionParser::resetLocalInitStackToHeight should capture the stack size before iterating |
| [d329e095fc8c](https://github.com/WebKit/WebKit/commit/d329e095fc8c) | 2025-11-12 | 299313 | CVE-2025-43432 | WasmFunctionParser should reference its signature |
| [ef9304e0e82b](https://github.com/WebKit/WebKit/commit/ef9304e0e82b) | 2025-11-12 | 297958 | CVE-2025-43434 | Retain the TypeDefinition underlying the Wasm::Type in Wasm::Global and Wasm::Table |
| [e03b456698ea](https://github.com/WebKit/WebKit/commit/e03b456698ea) | 2025-12-12 | 301211 |  | operationIterateResults needs to truncate i32 results |
| [1a85d4fc2323](https://github.com/WebKit/WebKit/commit/1a85d4fc2323) | 2025-12-17 | 301324 |  | Wasm OMG Catch entry should setup pinned registers at prologue |
| [024280c2ff92](https://github.com/WebKit/WebKit/commit/024280c2ff92) | 2026-03-04 | 304086 |  | Fix Wasm validation of unreachable locals |
| [9f07374e9eb2](https://github.com/WebKit/WebKit/commit/9f07374e9eb2) | 2026-08-23 | 316791 | CVE-2026-65334 | Do not clone patchpoints for Wasm calls within a try block |
| [9a17cd1100ad](https://github.com/WebKit/WebKit/commit/9a17cd1100ad) | 2026-08-25 | 316918 | CVE-2026-64780 | Procedure::usesSIMD() not set when OMG inlines a SIMD callee into a non-SIMD root |
| [d4cc811eae0d](https://github.com/WebKit/WebKit/commit/d4cc811eae0d) | 2026-12-09 | 323029 |  | [Wasm] Concurrent marker can read a freed Wasm::Memory in JSWebAssemblyMemory::visitChildren |
| [d58828788190](https://github.com/WebKit/WebKit/commit/d58828788190) | 2026-12-17 | 327322 | CVE-2026-132518 | Align wasm stack overflow mechanism with JS's |

## Crashes and wrong results

WebKit's history doesn't mark these as security fixes. Most stop a crash or a wrong result, a few repair memory errors, and some only add a check. [YARR] is the part for regular expressions, which runs with every JIT setting.

Some are smaller than the original. The rest of them needs code that this source doesn't have, or it could break something here: 939e7000670a, 1b422914d55f, 40aa4a427250, 44751c805963, 4298267945e8, 5590f2e70615, 596c3527f5dd, 6c2b9f1cb0e6, 7a35a1699bc9, 809225dd00f5, 081b436d5c7a, a07f08e06e03, b05d16f9ce83, c6956e26bf70 and df5a49f70d9d. 75529ed6e070 is solved in another way.

One change isn't from WebKit. Optimized WebAssembly code clears the number of its last call as soon as it starts. Without that, an exception could find a number that an older function left there.

| Change | Date | Bug | What it does |
| --- | --- | --- | --- |
| [c4f8b92246b4](https://github.com/WebKit/WebKit/commit/c4f8b92246b4) | 2024-02-06 | 268713 | Detect mmap() failure in OSAllocator::tryReserveUncommittedAligned() |
| [5f1ac6454783](https://github.com/WebKit/WebKit/commit/5f1ac6454783) | 2024-02-16 | 269509 | Preserve sign of NaN operands in fsub{32,64} |
| [aa59663cc33a](https://github.com/WebKit/WebKit/commit/aa59663cc33a) | 2024-02-16 | 269536 | Check JSManagedValue::m\_lock |
| [3ee7e4fc30fd](https://github.com/WebKit/WebKit/commit/3ee7e4fc30fd) | 2024-02-19 | 269729 | Emit logical right-shift for unsigned div in BBQ JIT |
| [a6fdfba9eced](https://github.com/WebKit/WebKit/commit/a6fdfba9eced) | 2024-02-20 | 269785 | Add missed "cc" inline asm clobber to ARM64 memory operations |
| [3790f1e3cc0a](https://github.com/WebKit/WebKit/commit/3790f1e3cc0a) | 2024-02-23 | 246274 | Don't optimize String.prototype.replace for RegExp searchValue with non-numeric lastIndex. |
| [67969c218ddf](https://github.com/WebKit/WebKit/commit/67969c218ddf) | 2024-03-13 | 267011 | RegExp /u flag doesn't respect atomicity of surrogate pairs |
| [4b84428a9535](https://github.com/WebKit/WebKit/commit/4b84428a9535) | 2024-04-06 | 272274 | `RegExp.prototype[Symbol.matchAll]` should respect `v` flag |
| [3d5ca0a94876](https://github.com/WebKit/WebKit/commit/3d5ca0a94876) | 2024-04-09 | 272346 | Fix BBQ JIT handling of remu(x, -1) |
| [939e7000670a](https://github.com/WebKit/WebKit/commit/939e7000670a) | 2024-04-15 | 270425 | URL::setHostAndPort() needs to be aware of host delimiters |
| [93db8886b0d3](https://github.com/WebKit/WebKit/commit/93db8886b0d3) | 2024-04-24 | 272659 | Nested duplicate named capturing groups in regex is not syntax error |
| [9d09c5e0ff19](https://github.com/WebKit/WebKit/commit/9d09c5e0ff19) | 2024-05-12 | 258559 | Use consistent error message for RegExpExec when this value is not a RegExp object |
| [fafab4133900](https://github.com/WebKit/WebKit/commit/fafab4133900) | 2024-05-16 | 273254 | [Yarr] Regex Lookbehinds differs from v8 |
| [59012130505d](https://github.com/WebKit/WebKit/commit/59012130505d) | 2024-05-24 | 274691 | Speculative mitigation against a crash involving CodeBlock::m\_metadata. |
| [fc1a7277fce0](https://github.com/WebKit/WebKit/commit/fc1a7277fce0) | 2024-05-24 | 274672 | Make a bit defensive on jettisoning |
| [966bb6ff4463](https://github.com/WebKit/WebKit/commit/966bb6ff4463) | 2024-05-28 | 274783 | Enforce bounds checking in FixedVector |
| [bd841a095367](https://github.com/WebKit/WebKit/commit/bd841a095367) | 2024-05-29 | 274856 | Add bounds check to TrailingArray |
| [8f9d6d2b9c5f](https://github.com/WebKit/WebKit/commit/8f9d6d2b9c5f) | 2024-06-06 | 275160 | REGRESSION (iOS 17.5): Method call silently fails since iOS 17.5/ MacOS 14.5 after a warmup period |
| [e873e2350b35](https://github.com/WebKit/WebKit/commit/e873e2350b35) | 2024-06-14 | 275470 | Do not modify valueRegs until we no longer jump to failure path |
| [033f2d498da1](https://github.com/WebKit/WebKit/commit/033f2d498da1) | 2024-06-25 | 275836 | Use CoW related ArrayMode only for appropriate array types |
| [8802eec90fd4](https://github.com/WebKit/WebKit/commit/8802eec90fd4) | 2024-07-01 | 275528 | SEGV YarrJIT.h:350:28 |
| [02429197cd90](https://github.com/WebKit/WebKit/commit/02429197cd90) | 2024-07-10 | 275939 | Negative exponent exception for BigInt not thrown in JIT compiler |
| [cf8997ca4715](https://github.com/WebKit/WebKit/commit/cf8997ca4715) | 2024-07-24 | 276911 | Prevent GC from collecting plan dependencies while inside B3::generate() |
| [a07f08e06e03](https://github.com/WebKit/WebKit/commit/a07f08e06e03) | 2024-08-13 | 278008 | Fix tryAppendIncrementAddress in B3LowerToAir |
| [67c8ea6bd1f0](https://github.com/WebKit/WebKit/commit/67c8ea6bd1f0) | 2024-08-19 | 277895 | Atomics.and returns incorrect number type in JIT compiler |
| [5c92de6a61ab](https://github.com/WebKit/WebKit/commit/5c92de6a61ab) | 2024-08-28 | 278810 | Inlined in\_by\_val does not have ValueProfile thus we should check that condition before using ValueProfile from OSR exit |
| [78f27049a0ff](https://github.com/WebKit/WebKit/commit/78f27049a0ff) | 2024-09-10 | 277546 | Primitives (number, string, null, etc.) thrown from JS pass through catch\_all in wasm |
| [9ce98e026db3](https://github.com/WebKit/WebKit/commit/9ce98e026db3) | 2024-09-10 | 279384 | Ensure StructureStubInfoClearingWatchpoint does not outlive its CodeBlock |
| [ba44420c913e](https://github.com/WebKit/WebKit/commit/ba44420c913e) | 2024-09-12 | 279570 | ObjectAllocationSinking should not omit phi insertion when pointer follows to the same value |
| [d66fa25fde99](https://github.com/WebKit/WebKit/commit/d66fa25fde99) | 2024-10-01 | 280576 | `Object.assign` shouldn't do batching when sources argument contains target object |
| [548b60525e35](https://github.com/WebKit/WebKit/commit/548b60525e35) | 2024-10-28 | 282200 | ASAN\_TRAP \| Yarr::CharacterClassConstructor::unicodeOpSorted due to out of order Unicode Case Folding |
| [596c3527f5dd](https://github.com/WebKit/WebKit/commit/596c3527f5dd) | 2024-10-28 | 281648 | Make [JSManagedValue initWithValue:] more robust against clients using it from non-main threads |
| [7412f6569367](https://github.com/WebKit/WebKit/commit/7412f6569367) | 2024-11-12 | 282930 | Wasm JIT plans should store barrier manually since taking a lock doesn't do it |
| [2cba369d0b95](https://github.com/WebKit/WebKit/commit/2cba369d0b95) | 2024-11-27 | 283641 | Air shuffles should not use fringe destination as scratch |
| [e2a9ba4461a4](https://github.com/WebKit/WebKit/commit/e2a9ba4461a4) | 2024-12-05 | 284119 | ThreadSafeWeakPtrControlBlock should retain itself during the object's destruction |
| [561a9d8fc5e3](https://github.com/WebKit/WebKit/commit/561a9d8fc5e3) | 2024-12-11 | 284245 | AtomicsIsLockFree should not be eliminated in DCE in JavaScriptCore |
| [7306487fe01e](https://github.com/WebKit/WebKit/commit/7306487fe01e) | 2024-12-13 | 284661 | PutByValAlias may apply for resizable array |
| [a1fc5cb7c15c](https://github.com/WebKit/WebKit/commit/a1fc5cb7c15c) | 2024-12-15 | 284691 | Add bounds checks to FastBitVector |
| [54e08075c3f0](https://github.com/WebKit/WebKit/commit/54e08075c3f0) | 2024-12-18 | 256437 | Iterator should throw a TypeError when it is String/BigInt/Symbol in Baseline JIT |
| [21aeaad6009a](https://github.com/WebKit/WebKit/commit/21aeaad6009a) | 2025-01-03 | 285363 | DataViewSet should initialize tempFPR when the data byte size is less than 8 |
| [016bc646b9f3](https://github.com/WebKit/WebKit/commit/016bc646b9f3) | 2025-01-06 | 285461 | ObjectAllocationSinking shouldn't produce Phis to the values it's about to phantom. |
| [5aa0914c99ba](https://github.com/WebKit/WebKit/commit/5aa0914c99ba) | 2025-01-14 | 285179 | Retry with SlowPutArrayStorage properly |
| [7ee275e0aed2](https://github.com/WebKit/WebKit/commit/7ee275e0aed2) | 2025-01-14 | 285939 | YarrPattern copyTerm can fail |
| [4298267945e8](https://github.com/WebKit/WebKit/commit/4298267945e8) | 2025-01-15 | 285800 | Gracefully handle stack overflow error from JS parser in class initializer syntax |
| [c6956e26bf70](https://github.com/WebKit/WebKit/commit/c6956e26bf70) | 2025-01-20 | 283108 | Report extra memory allocated by JSC::Exception and JSC::JSWebAssemblyException |
| [fd72eeb5d581](https://github.com/WebKit/WebKit/commit/fd72eeb5d581) | 2025-01-22 | 286327 | Do more checks at release time in WTF::Vector for hardening |
| [d30962803be5](https://github.com/WebKit/WebKit/commit/d30962803be5) | 2025-01-23 | 285807 | Increase Yarr matchLimit |
| [7adb2e46f423](https://github.com/WebKit/WebKit/commit/7adb2e46f423) | 2025-03-06 | 288223 | `\-` shouldn't be parsed as range with `v` flag |
| [557dbf9f51e8](https://github.com/WebKit/WebKit/commit/557dbf9f51e8) | 2025-03-11 | 289449 | DFG OSR entry should not use `CallFrame::argument` |
| [19b325a67af6](https://github.com/WebKit/WebKit/commit/19b325a67af6) | 2025-03-12 | 289609 | Make URL host and hostname setters handle @ correctly |
| [6b50bf7d55f0](https://github.com/WebKit/WebKit/commit/6b50bf7d55f0) | 2025-03-15 | 289804 | Stop coercing undefined->nan in NumberToStringWithRadix |
| [7c829d0e1c40](https://github.com/WebKit/WebKit/commit/7c829d0e1c40) | 2025-03-17 | 289789 | Make URL host/hostname setters handle @ and : even more correctly |
| [2f82f9ba3196](https://github.com/WebKit/WebKit/commit/2f82f9ba3196) | 2025-04-04 | 290990 | Fix corner case in BBQJIT LRU usage |
| [e4c6a4e74929](https://github.com/WebKit/WebKit/commit/e4c6a4e74929) | 2025-04-20 | 284612 | Array.prototype.pop does not throw an exception when array is frozen |
| [809225dd00f5](https://github.com/WebKit/WebKit/commit/809225dd00f5) | 2025-04-22 | 291869 | WasmBBQJIT should clear high bits when returning Int32 |
| [ab6288d351f1](https://github.com/WebKit/WebKit/commit/ab6288d351f1) | 2025-04-24 | 290567 | RegExp Unicode JIT treats escaped surrogate followed by literal surrogate as surrogate pair |
| [0582309eda99](https://github.com/WebKit/WebKit/commit/0582309eda99) | 2025-05-06 | 292338 | `ModuleProgramExecutable::create` exception check |
| [25fa411b1ea6](https://github.com/WebKit/WebKit/commit/25fa411b1ea6) | 2025-05-21 | 292875 | Segfault calling local variable after await and garbage collection |
| [c07d637bf020](https://github.com/WebKit/WebKit/commit/c07d637bf020) | 2025-05-22 | 292429 | RegExp with the v flag should correctly handle nested inverted character classes |
| [9126da39238b](https://github.com/WebKit/WebKit/commit/9126da39238b) | 2025-05-23 | 263881 | BitURShift is eliminated when toString has an effect |
| [96299421a779](https://github.com/WebKit/WebKit/commit/96299421a779) | 2025-06-13 | 294420 | Eagerly unlinking CodeBlock when jettisoning |
| [b51df8f033c8](https://github.com/WebKit/WebKit/commit/b51df8f033c8) | 2025-06-13 | 294469 | Ensure PolymorphicCallNode is unlinked when it is detached from CallLinkInfo |
| [e6bba582bc4a](https://github.com/WebKit/WebKit/commit/e6bba582bc4a) | 2025-06-16 | 294545 | Ensure all visitWeak is called from StructureStubInfo |
| [1521a0feb21f](https://github.com/WebKit/WebKit/commit/1521a0feb21f) | 2025-07-09 | 295635 | [libPAS] Harden against double frees |
| [95db096dfd5b](https://github.com/WebKit/WebKit/commit/95db096dfd5b) | 2025-08-08 | 297157 | Throw instead of crash on OOM in Symbol.p.toString |
| [0815b27e11c0](https://github.com/WebKit/WebKit/commit/0815b27e11c0) | 2025-09-15 | 298912 | Check for exception in IntlSegmenter |
| [cf0e17e68442](https://github.com/WebKit/WebKit/commit/cf0e17e68442) | 2025-09-30 | 299242 | Math.random JIT path uses arithmetic instead of logical right shifts |
| [5c9ea3c73f31](https://github.com/WebKit/WebKit/commit/5c9ea3c73f31) | 2025-10-24 | 301435 | Wasm: Fix loop OSR entry to BBQ with live FPRs |
| [8b4d423492d0](https://github.com/WebKit/WebKit/commit/8b4d423492d0) | 2025-10-28 | 301532 | Allow resource requests to port 0 when using a custom scheme |
| [1cc97586cd6b](https://github.com/WebKit/WebKit/commit/1cc97586cd6b) | 2025-12-02 | 303299 | OpaqueJSString::tryCreate(String&&) omits isolatedCopy |
| [d21256503ee6](https://github.com/WebKit/WebKit/commit/d21256503ee6) | 2026-01-20 | 305192 | `RegExp.prototype [ %Symbol.split% ]` Incorrectly Uses Fast Path when `limit` is not a Number |
| [77c9af245a2e](https://github.com/WebKit/WebKit/commit/77c9af245a2e) | 2026-01-22 | 304696 | Relax OSRAvailability validation around phantom arguments-like objects |
| [dc60e5a7e380](https://github.com/WebKit/WebKit/commit/dc60e5a7e380) | 2026-01-22 | 305721 | ArithMul strength reduction should insert original checks even for constants |
| [2103ad5a4626](https://github.com/WebKit/WebKit/commit/2103ad5a4626) | 2026-02-07 | 306981 | Punycode encode U+0138 in the host of a displayed URL |
| [8396ad321ad0](https://github.com/WebKit/WebKit/commit/8396ad321ad0) | 2026-02-09 | 307363 | Fix edge case issue of cached imm in ARM64 |
| [6219e9ebc052](https://github.com/WebKit/WebKit/commit/6219e9ebc052) | 2026-02-15 | 307964 | [YARR] Fix false negative matching Unicode regexp with inverted character class |
| [7f53c2a455ab](https://github.com/WebKit/WebKit/commit/7f53c2a455ab) | 2026-02-16 | 307962 | [YARR] Fix word boundary assertion corrupting position with surrogate pairs in bytecode interpreter |
| [f458b13465b1](https://github.com/WebKit/WebKit/commit/f458b13465b1) | 2026-02-18 | 308047 | [YARR] Fix tryConsumeBackReference pos corruption with surrogate pairs in interpreter |
| [09dc962c7d55](https://github.com/WebKit/WebKit/commit/09dc962c7d55) | 2026-02-20 | 308045 | [YARR] Fix operand reversal in non-greedy backreference max count check in JIT |
| [2fb117dc7dcd](https://github.com/WebKit/WebKit/commit/2fb117dc7dcd) | 2026-02-25 | 308425 | [YARR] JIT non-greedy backreference should restore index on backtrack failure |
| [0bebf49082ee](https://github.com/WebKit/WebKit/commit/0bebf49082ee) | 2026-03-02 | 308738 | [YARR] Clear captures when backtracking out of positive lookahead in JIT |
| [13f7de0a8f94](https://github.com/WebKit/WebKit/commit/13f7de0a8f94) | 2026-03-04 | 309146 | String#replace should not do surrogate-aware advancement for non-unicode regexps |
| [d9b3841d9b3f](https://github.com/WebKit/WebKit/commit/d9b3841d9b3f) | 2026-03-04 | 309204 | DFG iterator\_next / iterator\_open should emit Phantom for uses before emitting ForceOSRExit |
| [dfddac02cb48](https://github.com/WebKit/WebKit/commit/dfddac02cb48) | 2026-03-09 | 309541 | DFG should preserve ToNumber side-effect for Math.pow with one argument |
| [a3789656ce60](https://github.com/WebKit/WebKit/commit/a3789656ce60) | 2026-03-12 | 309857 | DFG strength reduction should not clobber lastIndex found via SetRegExpObjectLastIndex |
| [e8f0cb20dfb0](https://github.com/WebKit/WebKit/commit/e8f0cb20dfb0) | 2026-03-14 | 309953 | RegExpMatchFastGlobal should have NodeMustGenerate to prevent FTL DCE |
| [131349b225e3](https://github.com/WebKit/WebKit/commit/131349b225e3) | 2026-03-17 | 310065 | Check for all indexed accessors in Array.p.concat |
| [6f0008f50e57](https://github.com/WebKit/WebKit/commit/6f0008f50e57) | 2026-03-25 | 310502 | Add missing NodeMustGenerate to RegExpExecNonGlobalOrSticky and DataViewGetByteLength |
| [3b3138e0af6c](https://github.com/WebKit/WebKit/commit/3b3138e0af6c) | 2026-03-26 | 310800 | BitVector::mergeSlow reads out of bounds when `this` is larger than `other` |
| [ca5992c5df21](https://github.com/WebKit/WebKit/commit/ca5992c5df21) | 2026-03-26 | 309870 | [YARR] Greedy/non-greedy non-BMP character class should not advance index past end-of-input |
| [a7bba6da6eaf](https://github.com/WebKit/WebKit/commit/a7bba6da6eaf) | 2026-03-27 | 310801 | BitVector::filterSlow fails to zero trailing words when other is inline |
| [b217ae6e96cf](https://github.com/WebKit/WebKit/commit/b217ae6e96cf) | 2026-03-31 | 310986 | URL: handle backslash correctly for non-special URLs |
| [c16330f64843](https://github.com/WebKit/WebKit/commit/c16330f64843) | 2026-04-01 | 307699 | Web Content crashes in ICU (SIGSEGV) when Date.toLocaleString() is called from Worker message handler |
| [83895848013f](https://github.com/WebKit/WebKit/commit/83895848013f) | 2026-04-06 | 311505 | `isWithinPowerOfTwo` is unsound for BitAnd with negative mask in DFG BackwardsPropagation |
| [291f0457787d](https://github.com/WebKit/WebKit/commit/291f0457787d) | 2026-04-08 | 311779 | DFG constant folding doesn't handle top correctly in CheckIsConstant |
| [24d4993f2796](https://github.com/WebKit/WebKit/commit/24d4993f2796) | 2026-04-09 | 311887 | RegExp exec/test should reload internal RegExp after ToLength(lastIndex) |
| [75529ed6e070](https://github.com/WebKit/WebKit/commit/75529ed6e070) | 2026-04-09 | 311776 | [libpas] atomic-load gets CSE-ed while it can be changed concurrently |
| [f30b516527da](https://github.com/WebKit/WebKit/commit/f30b516527da) | 2026-04-09 | 311612 | [YARR] `quantifyAtom` should handle `nullopt` from `copyTerm` on stack exhaustion |
| [d55d921dd45a](https://github.com/WebKit/WebKit/commit/d55d921dd45a) | 2026-04-11 | 311734 | Short-circuit assignment should not overwrite read-only locals |
| [a03517078f7e](https://github.com/WebKit/WebKit/commit/a03517078f7e) | 2026-04-22 | 312689 | [BBQ] floating point min/max handle negative zero incorrectly |
| [787be9470e19](https://github.com/WebKit/WebKit/commit/787be9470e19) | 2026-04-23 | 312682 | Fix BBQ constant folding for integer div/rem with INT\_MIN and -1 |
| [062fabff2067](https://github.com/WebKit/WebKit/commit/062fabff2067) | 2026-04-24 | 313158 | In unicode mode, non-capturing groups and modifiers increment the number of available backreferences |
| [1088aa8bd998](https://github.com/WebKit/WebKit/commit/1088aa8bd998) | 2026-04-24 | 312948 | [YARR] Reject dangling hyphen in class set under `/v` flag |
| [b05d16f9ce83](https://github.com/WebKit/WebKit/commit/b05d16f9ce83) | 2026-04-28 | 307841 | Save source offset for evaluating Wasm constant expressions |
| [5e11f74dc496](https://github.com/WebKit/WebKit/commit/5e11f74dc496) | 2026-05-04 | 314010 | Call `ensureStillAliveHere` after `vmCall` in FTL `ArrayIndexOf`/`Includes` |
| [53d5133d6b99](https://github.com/WebKit/WebKit/commit/53d5133d6b99) | 2026-05-07 | 314255 | [libpas] `fast_large_free_heap` has inverted max-heap invariant checks |
| [6e299de4c1ae](https://github.com/WebKit/WebKit/commit/6e299de4c1ae) | 2026-05-07 | 314271 | [libpas] Fix race in `pas_bitfit_directory_take_last_empty` |
| [eccbe3f8845e](https://github.com/WebKit/WebKit/commit/eccbe3f8845e) | 2026-05-08 | 314368 | [libpas] `large_utility_aligned_allocator` unconditionally calls give\_back on allocation failure |
| [d73a66dd5be2](https://github.com/WebKit/WebKit/commit/d73a66dd5be2) | 2026-05-10 | 314475 | [YARR] `containsCapturingTerms` should guard against stack overflow |
| [f44dcfd3c922](https://github.com/WebKit/WebKit/commit/f44dcfd3c922) | 2026-05-11 | 312690 | Input Position Corruption in Yarr Backreference Backward Matching via `tryReadBackward` Surrogate Pair Rewind |
| [a64b9e0912a4](https://github.com/WebKit/WebKit/commit/a64b9e0912a4) | 2026-05-12 | 312687 | Incorrect Math.round Result via floor(x+0.5) JIT Fast Path |
| [e1cdfab158f3](https://github.com/WebKit/WebKit/commit/e1cdfab158f3) | 2026-05-22 | 312688 | YARR Interpreter Omits Named Group from `indices.groups` via Unconditional Tracking-Slot Reset on Backtrack |
| [69ec4dddc261](https://github.com/WebKit/WebKit/commit/69ec4dddc261) | 2026-05-28 | 315603 | Undefined variable error messages for extremely long variable names shouldn't crash |
| [1b422914d55f](https://github.com/WebKit/WebKit/commit/1b422914d55f) | 2026-05-29 | 172456 | Move FTL stack overflow check to prologue |
| [36a3e59badd1](https://github.com/WebKit/WebKit/commit/36a3e59badd1) | 2026-05-30 | 315856 | [Wasm] Fix JS Table.grow with a default value |
| [faf717c136d1](https://github.com/WebKit/WebKit/commit/faf717c136d1) | 2026-06-02 | 316056 | [YARR] `putRange()` misses Unicode canonical equivalents U+017F and U+212A for ASCII ranges |
| [95d80761e676](https://github.com/WebKit/WebKit/commit/95d80761e676) | 2026-06-03 | 316180 | [YARR] Fix NonGreedy backtracking |
| [7a35a1699bc9](https://github.com/WebKit/WebKit/commit/7a35a1699bc9) | 2026-06-04 | 316280 | [Wasm] `Table` constructor should fill funcref tables when the default value is a wrapper function |
| [5fe4838cb7d1](https://github.com/WebKit/WebKit/commit/5fe4838cb7d1) | 2026-06-05 | 316378 | [Yarr] YarrInterpreter Greedy backtracking should finish its parentheses by trying up to max count |
| [8f27e23da3f5](https://github.com/WebKit/WebKit/commit/8f27e23da3f5) | 2026-07-05 | 318596 | `TypedArray.from()` spuriously throws when `mapFn` detaches or shrinks |
| [f854abcc8468](https://github.com/WebKit/WebKit/commit/f854abcc8468) | 2026-07-14 | 270257 | [WASM] BBQ JIT omits mask before shr operation |
| [338e02c8838a](https://github.com/WebKit/WebKit/commit/338e02c8838a) | 2026-07-15 | 319452 | DFG strength reduction folds a compiler-thread RegExp execution failure into a definite no-match |
| [bccb52eace5b](https://github.com/WebKit/WebKit/commit/bccb52eace5b) | 2026-07-16 | 269744 | BBQ: strength-reduce signed div/rem by negative power-of-two constants |
| [e08a16763c94](https://github.com/WebKit/WebKit/commit/e08a16763c94) | 2026-07-20 | 319161 | Fix out-of-bounds buffer index in userVisibleURL when probing for xn-- |
| [8c6275e14417](https://github.com/WebKit/WebKit/commit/8c6275e14417) | 2026-07-21 | 319932 | [YARR] `InputStream::reread()` should check the code unit before a trail surrogate, not after |
| [4bfd6c750726](https://github.com/WebKit/WebKit/commit/4bfd6c750726) | 2026-07-23 | 270832 | [Wasm] Fix OMG inlined stack origin lookup skipping deeper frames |
| [2bc1cfd939bb](https://github.com/WebKit/WebKit/commit/2bc1cfd939bb) | 2026-07-24 | 320153 | [YARR] Fix YarrInterpreter ignore-case with ASCII &lt;-> unicode character case |
| [9fc2f58ca9fc](https://github.com/WebKit/WebKit/commit/9fc2f58ca9fc) | 2026-07-24 | 318144 | instanceof prototype-chain IC condition mismatch (release assertion) |
| [98d0367d2247](https://github.com/WebKit/WebKit/commit/98d0367d2247) | 2026-07-27 | 320347 | [YARR] A ^ inside a parenthesis that can match empty does not anchor the pattern |
| [b128ddd863ab](https://github.com/WebKit/WebKit/commit/b128ddd863ab) | 2026-07-27 | 320348 | [YARR] The dot-star-wrapped-expression optimization is wrong for sticky patterns |
| [5590f2e70615](https://github.com/WebKit/WebKit/commit/5590f2e70615) | 2026-07-29 | 320520 | AdaptiveStringSearcher good-suffix shift table is one element too small |
| [72ea806faa21](https://github.com/WebKit/WebKit/commit/72ea806faa21) | 2026-07-29 | 317022 | Use overflow-safe range when choosing a switch jump table |
| [1566615170ec](https://github.com/WebKit/WebKit/commit/1566615170ec) | 2026-07-30 | 320620 | `EnumeratorNextUpdateIndexAndMode` should require the original array structure before using `InBoundsSaneChain` |
| [46a4b17efbe9](https://github.com/WebKit/WebKit/commit/46a4b17efbe9) | 2026-07-30 | 320611 | [YARR] Do not filter the contents of a negative lookahead in `optimizeBOL` |
| [29d016fbd9f4](https://github.com/WebKit/WebKit/commit/29d016fbd9f4) | 2026-08-02 | 320722 | [YARR] Do not filter the contents of a lookbehind in `optimizeBOL` |
| [540f0965c655](https://github.com/WebKit/WebKit/commit/540f0965c655) | 2026-08-02 | 320720 | [YARR] v-mode class set operations produce stale character widths |
| [b1b0566f244e](https://github.com/WebKit/WebKit/commit/b1b0566f244e) | 2026-08-07 | 321316 | Wasm table.copy should not use index to check identity |
| [6a1ef9a1ef99](https://github.com/WebKit/WebKit/commit/6a1ef9a1ef99) | 2026-08-09 | 321253 | [YARR] Interpreter should skip every once-through alternative after advancing the start position |
| [7b5e7da783f5](https://github.com/WebKit/WebKit/commit/7b5e7da783f5) | 2026-08-09 | 321252 | [YARR] `\P{...}` on the right side of a v-mode `&&` or `--` becomes a union |
| [fbb79b137a90](https://github.com/WebKit/WebKit/commit/fbb79b137a90) | 2026-08-11 | 321549 | Fix CallLinkInfo::m\_maxArgumentCountIncludingThisForVarargs feedback collection |
| [b7fac902847a](https://github.com/WebKit/WebKit/commit/b7fac902847a) | 2026-08-12 | 321422 | [YARR] Unicode property escapes ignore case-insensitivity in u and v modes |
| [3ddc7045b7c5](https://github.com/WebKit/WebKit/commit/3ddc7045b7c5) | 2026-08-19 | 322101 | DFG SwitchChar releases its operand before speculating that it is a string |
| [2165451fd3ee](https://github.com/WebKit/WebKit/commit/2165451fd3ee) | 2026-08-20 | 321409 | [YARR] `tryConsumeBackReference` should restore input position when a surrogate pair read fails in interpreter |
| [752ab9007271](https://github.com/WebKit/WebKit/commit/752ab9007271) | 2026-08-25 | 322333 | Deeply nested destructuring pattern crashes bytecode generation |
| [9f3eea6f4661](https://github.com/WebKit/WebKit/commit/9f3eea6f4661) | 2026-08-26 | 322371 | `DFGFixupPhase` should not clear `NodeMustGenerate` on checked arith nodes |
| [1c9b16dd56d5](https://github.com/WebKit/WebKit/commit/1c9b16dd56d5) | 2026-08-28 | 322037 | [YARR] Fix lastIndex and ^ handling in dotAll mode |
| [d545f589c8b7](https://github.com/WebKit/WebKit/commit/d545f589c8b7) | 2026-08-29 | 322889 | DFG `StringReplace` constant folding steps into a surrogate pair after an empty match for unicode RegExps |
| [38281d033aee](https://github.com/WebKit/WebKit/commit/38281d033aee) | 2026-08-31 | 322962 | [YARR] A character following a class set operand in a `/v` class adds `U+0000` |
| [731652af64ff](https://github.com/WebKit/WebKit/commit/731652af64ff) | 2026-09-01 | 323085 | Fix Structure transition wrong checking issues |
| [74d9ff91dbb7](https://github.com/WebKit/WebKit/commit/74d9ff91dbb7) | 2026-09-01 | 323131 | Object.freeze should bump megamorphic IC epoch |
| [41776a35d958](https://github.com/WebKit/WebKit/commit/41776a35d958) | 2026-09-02 | 323254 | Deleting a property of a dictionary prototype in place does not invalidate the megamorphic store cache |
| [111d7edcecd1](https://github.com/WebKit/WebKit/commit/111d7edcecd1) | 2026-09-08 | 323583 | `RegExpTestInline` crashes when `deleteAllCode()` runs during a DFG/FTL compilation |
| [1a29b8cfcf8d](https://github.com/WebKit/WebKit/commit/1a29b8cfcf8d) | 2026-09-08 | 323496 | [YARR] `\-` following a class set operand in a `/v` class throws a SyntaxError |
| [ccdcb8a026c0](https://github.com/WebKit/WebKit/commit/ccdcb8a026c0) | 2026-09-09 | 323639 | Array element clearing goes through libc memset and races the concurrent marker |
| [db10a0f61674](https://github.com/WebKit/WebKit/commit/db10a0f61674) | 2026-09-09 | 319303 | Stale IC when a custom accessor on a previously flattened dictionary is shadowed |
| [eb64f293d84c](https://github.com/WebKit/WebKit/commit/eb64f293d84c) | 2026-09-09 | 323796 | Emit WTF::storeStoreFence before assigning to RegExp::m\_regExpJITCode |
| [f6b9f5b24d8f](https://github.com/WebKit/WebKit/commit/f6b9f5b24d8f) | 2026-09-10 | 323913 | Fix dead-lock in Structure::flattenDictionaryStructure |
| [5d1761dffb00](https://github.com/WebKit/WebKit/commit/5d1761dffb00) | 2026-09-13 | 323640 | Extract `CheckInBounds` from `StringAt` and `StringCodePointAt` |
| [418114c05c3e](https://github.com/WebKit/WebKit/commit/418114c05c3e) | 2026-09-14 | 324124 | DFG folds a module variable to a stale value after an import cycle |
| [a0e2a50e76fc](https://github.com/WebKit/WebKit/commit/a0e2a50e76fc) | 2026-09-15 | 324226 | `sizeOfVarargs` truncates a strict arguments object's length to 32 bits |
| [ae0a88e6c1a7](https://github.com/WebKit/WebKit/commit/ae0a88e6c1a7) | 2026-09-17 | 324402 | [YARR] `\k<name>` in a lookbehind matches empty when the group was opened last |
| [3e27303e85c7](https://github.com/WebKit/WebKit/commit/3e27303e85c7) | 2026-09-29 | 324036 | Intl.Segmenter containing() should stay on a supplementary boundary |
| [24e354459de9](https://github.com/WebKit/WebKit/commit/24e354459de9) | 2026-09-30 | 325756 | Tagged template with a super property tag should be called with the current `this` |
| [f325c4f3adb7](https://github.com/WebKit/WebKit/commit/f325c4f3adb7) | 2026-09-30 | 325499 | Keep NodeMustGenerate on checked DFG rounding |
| [b985a89bbd4e](https://github.com/WebKit/WebKit/commit/b985a89bbd4e) | 2026-10-05 | 159968 | Unary `+` changes evaluation order |
| [13714a5887a5](https://github.com/WebKit/WebKit/commit/13714a5887a5) | 2026-10-11 | 326632 | DFG backwards propagation should not treat non-integer constants as within power of two |
| [78c68289ca4f](https://github.com/WebKit/WebKit/commit/78c68289ca4f) | 2026-10-14 | 327491 | TypedArray / ArrayBuffer constructions throw range error for negative length |
| [a1b4772be709](https://github.com/WebKit/WebKit/commit/a1b4772be709) | 2026-10-16 | 327768 | Six-operand `MoveConditionallyTest64` should declare its test operands as 64-bit |
| [7febf0a4de26](https://github.com/WebKit/WebKit/commit/7febf0a4de26) | 2026-10-19 | 328086 | DFG Array.push with 0-argument should throw an error when length is not writable |
| [cd506b1d33fd](https://github.com/WebKit/WebKit/commit/cd506b1d33fd) | 2026-10-19 | 328024 | Object allocation sinking should escape allocations without recursion |
| [e6f2e2c20132](https://github.com/WebKit/WebKit/commit/e6f2e2c20132) | 2026-10-19 | 328022 | DFG strength reduction should not crash when a folded string is too long |
| [5d5248a69a1e](https://github.com/WebKit/WebKit/commit/5d5248a69a1e) | 2026-10-20 | 327984 | Install the private class brand before evaluating class elements |
| [df5a49f70d9d](https://github.com/WebKit/WebKit/commit/df5a49f70d9d) | 2026-10-20 | 328174 | B3 ReduceStrength should not fold Trunc(SShr(Shl(SExt32(x), c), c)) to x for a negative c |
| [dd24421c844b](https://github.com/WebKit/WebKit/commit/dd24421c844b) | 2026-10-21 | 328284 | DFG should not compile `op_has_private_name` as `InById` |
| [191803bb2304](https://github.com/WebKit/WebKit/commit/191803bb2304) | 2026-10-23 | 328417 | RegExp legacy static properties should not crash when the lazy re-match fails |
| [081b436d5c7a](https://github.com/WebKit/WebKit/commit/081b436d5c7a) | 2026-11-02 | 329727 | Fix ARM64 branch range checks, conditional branch relinking, and the probe's pc |
| [131c95e85e08](https://github.com/WebKit/WebKit/commit/131c95e85e08) | 2026-11-02 | 329717 | Fix ARM64 load-exclusive / store-exclusive atomic sequences |
| [d4e7125a755c](https://github.com/WebKit/WebKit/commit/d4e7125a755c) | 2026-11-02 | 329721 | Fix ARM64 MacroAssembler memory accesses |
| [40aa4a427250](https://github.com/WebKit/WebKit/commit/40aa4a427250) | 2026-11-03 | 329725 | Fix operand semantics of some ARM64 and x86\_64 integer operations |
| [02eafd54da8a](https://github.com/WebKit/WebKit/commit/02eafd54da8a) | 2026-11-09 | 330740 | Fix IsoCellSet::contains for precise allocations |
| [44751c805963](https://github.com/WebKit/WebKit/commit/44751c805963) | 2026-11-12 | 331238 | TypedArray indexOf, includes, and lastIndexOf can match an out-of-range double |
| [6de6cc391264](https://github.com/WebKit/WebKit/commit/6de6cc391264) | 2026-11-20 | 331646 | Float16Array and Float32Array indexOf, includes, and lastIndexOf can match an inexact int32 |
| [c12fd6ecc10e](https://github.com/WebKit/WebKit/commit/c12fd6ecc10e) | 2026-11-20 | 332485 | Fix running heap finalizers when one adds or removes a heap finalizer |
| [4d22f1c2bc40](https://github.com/WebKit/WebKit/commit/4d22f1c2bc40) | 2026-12-06 | 333763 | Copy overlapping shared typed arrays from the original bytes |
| [5fa7d001759b](https://github.com/WebKit/WebKit/commit/5fa7d001759b) | 2026-12-09 | 335044 | Exception skips FTL catch handler when IC stub is discarded during its JS call |
| [1f6e5c542b82](https://github.com/WebKit/WebKit/commit/1f6e5c542b82) | 2026-12-11 | 335499 | Compound assignment to a property should not clobber its base before the put |
| [6c2b9f1cb0e6](https://github.com/WebKit/WebKit/commit/6c2b9f1cb0e6) | 2026-12-18 | 323584 | Don't replace existing m\_rareData in RegExp::updateMetadataFromPattern() |

## From iPadOS 17.7.3 to 17.7.12

Apple's own engine for the iPhone X and older chips has these too. The one for newer chips doesn't.

| Change | Date | Bug | CVE | What it does |
| --- | --- | --- | --- | --- |
| [c928bfc4f817](https://github.com/WebKit/WebKit/commit/c928bfc4f817) | 2024-08-05 | 276154 |  | Crash in JavaScriptCore: JSC::Yarr::Interpreter&lt;unsigned char>::matchDisjunction() |
| [ccef7b85cc9b](https://github.com/WebKit/WebKit/commit/ccef7b85cc9b) | 2024-08-12 | 277967 | CVE-2024-54534 | Use a WeakHashCountedSet for EventTargetSet |
| [f95652711d7e](https://github.com/WebKit/WebKit/commit/f95652711d7e) | 2024-08-23 | 278497 | CVE-2024-54479 | [WASM] Check subtyping in both directions for mutable globals and tables |
| [73a98da7fb81](https://github.com/WebKit/WebKit/commit/73a98da7fb81) | 2024-12-13 | 282450 | CVE-2024-54543 | TypedArray OutOfBounds gets ArrayModes need to report this to `def` |
| [032dd069dcf0](https://github.com/WebKit/WebKit/commit/032dd069dcf0) | 2024-12-18 | 282180 | CVE-2024-54508 | BBQJIT::addCatchToUnreachable should unbind all temps |
| [2d5e29d47324](https://github.com/WebKit/WebKit/commit/2d5e29d47324) | 2024-12-18 | 282661 | CVE-2024-54505 | DFG ToString should only care about Other uses when it can be Other |
| [82abacffb221](https://github.com/WebKit/WebKit/commit/82abacffb221) | 2024-12-18 | 283063 | CVE-2024-44308 | Don't allocate DFG register after a slow path |
| [71951f425f93](https://github.com/WebKit/WebKit/commit/71951f425f93) | 2025-04-03 | 285892 | CVE-2025-24264 | Eval call operations should update VM::topCallFrame |
| [d7bd7d8f7cdf](https://github.com/WebKit/WebKit/commit/d7bd7d8f7cdf) | 2025-04-03 | 285643 | CVE-2025-30427 | Puts to private fields shouldn't generate property conditions |
| [2a545562709a](https://github.com/WebKit/WebKit/commit/2a545562709a) | 2025-05-22 | 290834 | CVE-2025-31206, CVE-2025-31216, CVE-2025-43374 | ASSERTION FAILED: cell->isObject() in DFG when AbstractInterpreter handles GetGlobalObject |
| [ac09d743b182](https://github.com/WebKit/WebKit/commit/ac09d743b182) | 2025-06-04 | 288814 | CVE-2025-31215 | Null pointer dereference in JavaScriptCore llint\_op\_call. |
| [58218eebdaf5](https://github.com/WebKit/WebKit/commit/58218eebdaf5) | 2025-08-08 | 293730 | CVE-2025-43211 | DFG ASSERTION FAILED: Edge verification error: Node was expected to have type String but has type Cell |
| [90aa8070e1b6](https://github.com/WebKit/WebKit/commit/90aa8070e1b6) | 2025-08-08 | 291742 | CVE-2025-31278 | ASSERTION FAILED: from.isCell() at jsCast |

## Left out

These changes don't fit the older code and aren't in the engine. All but the first need WebAssembly or shared memory.

| Change | Date | Bug | What it does |
| --- | --- | --- | --- |
| [2a508351f154](https://github.com/WebKit/WebKit/commit/2a508351f154) | 2024-10-11 | 276192 | Web Inspector: UAF needs to be prevented for RemoteConnectionToTarget::m\_target member variable |
| [e7c63753e10a](https://github.com/WebKit/WebKit/commit/e7c63753e10a) | 2026-05-21 | 312314 | Remove unneeded m\_tasks append in DeferredWorkTimer::cancelPendingWorkSafe |
| [24362e675175](https://github.com/WebKit/WebKit/commit/24362e675175) | 2026-06-10 | 309538 | Make wasm name section parsing threadsafe |
| [acee67e9af1d](https://github.com/WebKit/WebKit/commit/acee67e9af1d) | 2026-06-16 | 309590 | Use-after-free of StreamingCompiler::m\_ticket |
| [15c117a5444a](https://github.com/WebKit/WebKit/commit/15c117a5444a) | 2026-07-02 | 314671 | DeferredWorkTimer should vend Weak references to Tickets |
| [6548b1fa69e2](https://github.com/WebKit/WebKit/commit/6548b1fa69e2) | 2026-11-03 | 324178 | Update MemoryHandle in place when growing non-shared bounds-checking memory |
| [fb5e9c4846aa](https://github.com/WebKit/WebKit/commit/fb5e9c4846aa) | 2026-12-21 | 328088 | Update cached memory base+size from Wasm::Memory |
| [1aa3d3d035b6](https://github.com/WebKit/WebKit/commit/1aa3d3d035b6) | 2026-12-23 | 328216 | Cancel Atomics.waitAsync tickets on the owning VM's thread |

Two more aren't needed. In this version, the watchpoints that [3f23dc57bfa8](https://github.com/WebKit/WebKit/commit/3f23dc57bfa8) (bug 288554) clears already check that their code is still in use. [fb3ec12e769d](https://github.com/WebKit/WebKit/commit/fb3ec12e769d) (bug 286835) only moves a check that is in the engine to another function.
