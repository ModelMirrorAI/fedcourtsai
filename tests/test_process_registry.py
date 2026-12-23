"""The committed frozen-process registry and the freeze constants built from it.

The golden values below pin the constants as they stood when they moved into
the registry, copied verbatim, and a commit on `staging` extends them with
what a promotion stamped once that stamp has synced back; the registry must
keep reproducing them exactly, types, order and clock included. The harness
boundaries are pinned as a prefix: the promotion record stamps a pending
boundary into the registry on `main` in a commit that may touch nothing else,
so a stamped row can follow the golden ones until that extension, and must
never move one of them.
"""

from __future__ import annotations

import json
import re
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import MappingProxyType
from typing import Any, get_args

import pytest

from fedcourtsai import process_version
from fedcourtsai.process_version import (
    COUNTING_WINDOWS,
    EVALUATE_BLESSING_LABELS,
    FROZEN_PROCESS_DIGESTS,
    FROZEN_SINCE,
    HARNESS_BOUNDARIES,
    BoundaryReach,
    HarnessBoundary,
    bless_moments,
    counting_instant,
    load_process_registry,
    registered_windows,
)
from fedcourtsai.schemas import CountingWindow, ProcessRegistry, RegistryBoundaryReach

_SRC = Path(process_version.__file__)
_REGISTRY_FILE = _SRC.with_name("process_registry.json")

_V8 = datetime(2026, 9, 16, 0, 26, 4, tzinfo=UTC)
_V9_SINCE = datetime(2026, 10, 11, 12, 0, 0, tzinfo=UTC)
_V10 = datetime(2026, 10, 20, 15, 24, 42, tzinfo=UTC)
_V11 = datetime(2026, 10, 23, 2, 37, 11, tzinfo=UTC)
_V12 = datetime(2026, 10, 25, 13, 40, 46, tzinfo=UTC)
_V13 = datetime(2026, 10, 26, 19, 0, 50, tzinfo=UTC)
_V14 = datetime(2026, 10, 29, 14, 16, 26, tzinfo=UTC)
_V15 = datetime(2026, 10, 30, 16, 38, 43, tzinfo=UTC)
_V16 = datetime(2026, 11, 1, 17, 45, 59, tzinfo=UTC)
_V17 = datetime(2026, 11, 2, 17, 51, 42, tzinfo=UTC)
_V18 = datetime(2026, 11, 6, 17, 45, 46, tzinfo=UTC)
_V19 = datetime(2026, 11, 7, 15, 59, 33, tzinfo=UTC)
_V20 = datetime(2026, 11, 8, 18, 17, 4, tzinfo=UTC)
_V21 = datetime(2026, 11, 12, 19, 49, 39, tzinfo=UTC)
_V23 = datetime(2026, 11, 14, 15, 51, 37, tzinfo=UTC)
_V24 = datetime(2026, 11, 18, 22, 3, 5, tzinfo=UTC)
_AI_WATCHLIST_V1 = datetime(2026, 11, 23, 20, 38, 50, tzinfo=UTC)
_V25 = datetime(2026, 12, 7, 2, 8, 24, tzinfo=UTC)
_V26 = datetime(2026, 12, 8, 0, 43, 44, tzinfo=UTC)
_V27 = datetime(2026, 12, 10, 23, 42, 0, tzinfo=UTC)
_V28 = datetime(2026, 12, 15, 22, 41, 10, tzinfo=UTC)
_AI_WATCHLIST_V2 = datetime(2026, 12, 17, 4, 39, 26, tzinfo=UTC)
_V29 = datetime(2026, 12, 18, 23, 38, 29, tzinfo=UTC)
_V30 = datetime(2026, 12, 20, 4, 40, 32, tzinfo=UTC)
_CODEX_AND_GEMINI = frozenset({"codex-baseline", "gemini-baseline"})

# proc-v31 replaces all six SCOTUS blessings (proc-v30's three predictors and
# the three judges carried from proc-v28) with its own pending six, which bless
# nothing until the carrying merge stamps them, so the carried map holds the
# slice's six alone.
GOLDEN_DIGESTS: dict[str, datetime] = {
    "sha256:2f02233129d28e4a4ef84ee669a3f282dd65745fbfb84724e20143654c356595": _AI_WATCHLIST_V1,
    "sha256:252637923098f82a0f12c6bb04e87f5ea97555ce32d016118a5fe0d63d03d192": _AI_WATCHLIST_V2,
    "sha256:18ea23c9c65685cb5a21d3203997aa1ac1f9448956b9f2afbd684841d7e4a2f6": _AI_WATCHLIST_V1,
    "sha256:b1f1f9e7245150c16b03ee71cde97cda2b3a886c34d05d7d8226d5b4a43eacb9": _AI_WATCHLIST_V2,
    "sha256:0499bed8e94cd689ad7b0372fd480a995fe5cacfe10c26c1bd8cc7001db78077": _AI_WATCHLIST_V2,
    "sha256:83cd084deac2b9b3ecd0cc179c0085710bc58a06e5426fd3f3b82cecd44c0dd3": _AI_WATCHLIST_V2,
}

GOLDEN_WINDOWS = (
    CountingWindow(
        label="proc-v8",
        digest="sha256:1a0b2bef2e367cd589e4800fa04de5b5110b41bf1ea159b3c51669ccc722e89a",
        predictor_id="claude-baseline",
        opens=_V8,
        closes=_V9_SINCE,
    ),
    CountingWindow(
        label="proc-v8",
        digest="sha256:70fee158526caa6870d43ace70c3781db39f644379c86c363538ebdefa57547c",
        predictor_id="codex-baseline",
        opens=_V8,
        closes=_V10,
    ),
    CountingWindow(
        label="proc-v8",
        digest="sha256:a9033e56819e775e561b802dec24bae437c17c751e5a7f5fa4b3eeb31383951f",
        predictor_id="gemini-baseline",
        opens=_V8,
        closes=_V10,
    ),
    CountingWindow(
        label="proc-v9",
        digest="sha256:605201bd8358473bcb8e7d59ee2d236d7be099756241333eec0f386b3400b734",
        predictor_id="claude-baseline",
        opens=_V9_SINCE,
        closes=_V11,
    ),
    CountingWindow(
        label="proc-v10",
        digest="sha256:7ab92dd4fb4d5e0889c4269bb2921676ad3917b6f86f71c8b26d3ac34a6574a4",
        predictor_id="codex-baseline",
        opens=_V10,
        closes=_V11,
    ),
    CountingWindow(
        label="proc-v10",
        digest="sha256:bee46e92d923594056bdb6c9770521ef5251b0d065c5957262d7f5a55dd7b434",
        predictor_id="gemini-baseline",
        opens=_V10,
        closes=_V11,
    ),
    CountingWindow(
        label="proc-v11",
        digest="sha256:d1487fc0280716c03c4f119b557b1579b0bb65df0fa4efa158a88ae02a6e5e54",
        predictor_id="claude-baseline",
        opens=_V11,
        closes=_V12,
    ),
    CountingWindow(
        label="proc-v11",
        digest="sha256:a711152d3e0082a9f5311e40348116c753247aba102ddc60e5979c7d292abe64",
        predictor_id="codex-baseline",
        opens=_V11,
        closes=_V12,
    ),
    CountingWindow(
        label="proc-v11",
        digest="sha256:c4213d78e7a7a6fc5f13d070a3bda326254c0189b7979f5e7b91a23d5608ad66",
        predictor_id="gemini-baseline",
        opens=_V11,
        closes=_V12,
    ),
    CountingWindow(
        label="proc-v12",
        digest="sha256:457d3e0e44be5ed4d2a5da50b0078129a08c0cd4d35108569ee058c53759513f",
        predictor_id="claude-baseline",
        opens=_V12,
        closes=_V13,
    ),
    CountingWindow(
        label="proc-v12",
        digest="sha256:87e57da6f663878435c82b1f527cb13eea1017130fcdb13b134e759583db60f4",
        predictor_id="codex-baseline",
        opens=_V12,
        closes=_V13,
    ),
    CountingWindow(
        label="proc-v12",
        digest="sha256:8057aacc92139d6caed4284137fd96ec5c008ddd60fa0c75a0752793369e07c9",
        predictor_id="gemini-baseline",
        opens=_V12,
        closes=_V13,
    ),
    CountingWindow(
        label="proc-v13",
        digest="sha256:6a176c287cf54ff3c7de82a67dbbf153048d395193187e205f3c702afbdec40d",
        predictor_id="claude-baseline",
        opens=_V13,
        closes=_V14,
    ),
    CountingWindow(
        label="proc-v13",
        digest="sha256:2827480e4427976147d8ad3250fc8ca8c9495e0a5808fe47a872abc6d649d354",
        predictor_id="codex-baseline",
        opens=_V13,
        closes=_V14,
    ),
    CountingWindow(
        label="proc-v13",
        digest="sha256:b69b2b3af71da1fd0e4e736ddb5424dd331c8787bfdbe0f6d354cb7b12fa2745",
        predictor_id="gemini-baseline",
        opens=_V13,
        closes=_V14,
    ),
    CountingWindow(
        label="proc-v14",
        digest="sha256:641ede79b901c3dead9f6dc49cd2fe94e350511b9bc3ac43d603c08919b8eddf",
        predictor_id="claude-baseline",
        opens=_V14,
        closes=_V15,
    ),
    CountingWindow(
        label="proc-v14",
        digest="sha256:231b2fd0b0381db5a321b479ad12793f5c9ef990942823e77029cbdec3caecc6",
        predictor_id="codex-baseline",
        opens=_V14,
        closes=_V15,
    ),
    CountingWindow(
        label="proc-v14",
        digest="sha256:725538ea76a7fc5bb3d37cd80dd6a7f2f24440f5b75e1644f0ece61656d62583",
        predictor_id="gemini-baseline",
        opens=_V14,
        closes=_V15,
    ),
    CountingWindow(
        label="proc-v15",
        digest="sha256:11ddd73ac5e4ef4d883f51997f00822dd737df2c9d52b0f8f599a27aa3dde31a",
        predictor_id="claude-baseline",
        opens=_V15,
        closes=_V16,
    ),
    CountingWindow(
        label="proc-v15",
        digest="sha256:3df3d7aa2267e392cf047493c336737c9ea5a30b310919e027eeb3a850027990",
        predictor_id="codex-baseline",
        opens=_V15,
        closes=_V16,
    ),
    CountingWindow(
        label="proc-v15",
        digest="sha256:274fea05cdeb0d3b004926de218364183603bbf331e3a2a5cdfcf7fe4909ec07",
        predictor_id="gemini-baseline",
        opens=_V15,
        closes=_V16,
    ),
    CountingWindow(
        label="proc-v16",
        digest="sha256:6a7047b68d17cc856aeabec7b557db010e775081f4efa58af5e9bf7d53417b94",
        predictor_id="claude-baseline",
        opens=_V16,
        closes=_V17,
    ),
    CountingWindow(
        label="proc-v16",
        digest="sha256:bf956e358b5e31f3d72302c1b660d638ce16e4c4a0fa542887dd0c591c275e04",
        predictor_id="codex-baseline",
        opens=_V16,
        closes=_V17,
    ),
    CountingWindow(
        label="proc-v16",
        digest="sha256:758b95e861e1913da28900f558837a2fdbc0c1f4a4341ae130be83cd7e752164",
        predictor_id="gemini-baseline",
        opens=_V16,
        closes=_V17,
    ),
    CountingWindow(
        label="proc-v17",
        digest="sha256:33a3f9f8f53a2f6cb53967a60d836c3ba29f0078c12306fb8696e15d7c674978",
        predictor_id="claude-baseline",
        opens=_V17,
        closes=_V18,
    ),
    CountingWindow(
        label="proc-v17",
        digest="sha256:5b6efbbb2270718377da537c3ea04c727a2a855ffdae684da2a313c003699593",
        predictor_id="codex-baseline",
        opens=_V17,
        closes=_V18,
    ),
    CountingWindow(
        label="proc-v17",
        digest="sha256:1389c40a89d22cb951b25dad96d18d307cef26db4f6b66cdd425ea8fcf0f49b6",
        predictor_id="gemini-baseline",
        opens=_V17,
        closes=_V18,
    ),
    CountingWindow(
        label="proc-v18",
        digest="sha256:89efeee9de0ee0425d638a910357e3b772cd82f034c6fe8c43d1e1ece2ab8af5",
        predictor_id="claude-baseline",
        opens=_V18,
        closes=_V19,
    ),
    CountingWindow(
        label="proc-v18",
        digest="sha256:591b96ed96dc8a9f7b95006f4a8a0efede0ad377229eb4080c0571612d59bafd",
        predictor_id="codex-baseline",
        opens=_V18,
        closes=_V19,
    ),
    CountingWindow(
        label="proc-v18",
        digest="sha256:78c7ec8425f379a06571ff5ed115c650c41c8d2ceb40399f4b88077b2848c595",
        predictor_id="gemini-baseline",
        opens=_V18,
        closes=_V19,
    ),
    CountingWindow(
        label="proc-v19",
        digest="sha256:1789dc26189e0e14ae71d9ed1f622751dd2c849d8fba4a85542336fab0b15080",
        predictor_id="claude-baseline",
        opens=_V19,
        closes=_V20,
    ),
    CountingWindow(
        label="proc-v19",
        digest="sha256:a939a164bc3cb0658e12c0c98b2300a878aecea15a93189e96579103382002d8",
        predictor_id="codex-baseline",
        opens=_V19,
        closes=_V20,
    ),
    CountingWindow(
        label="proc-v19",
        digest="sha256:889d53dc033d7303ca39cf2bf3faa859dc0886a296ed2f0ad5ac00edf96705b7",
        predictor_id="gemini-baseline",
        opens=_V19,
        closes=_V20,
    ),
    CountingWindow(
        label="proc-v20",
        digest="sha256:69076c7e6ef3b55358bbb298c3ab3e821f14f7ce165f7a1eed2e51a550f5ca21",
        predictor_id="claude-baseline",
        opens=_V20,
        closes=_V21,
    ),
    CountingWindow(
        label="proc-v20",
        digest="sha256:56f5da33ed8eeda29c8094135a9141710b69c76fb939abe281da85d263d238a7",
        predictor_id="codex-baseline",
        opens=_V20,
        closes=_V21,
    ),
    CountingWindow(
        label="proc-v20",
        digest="sha256:154ba5e6732eb9627dfa988245cba7a2f5a5682fa4b9bf6ac5d0c7e6e4e984de",
        predictor_id="gemini-baseline",
        opens=_V20,
        closes=_V21,
    ),
    CountingWindow(
        label="proc-v21",
        digest="sha256:b61115d400ce9267e594df12aa530e5a53f6412fb350ec04fc5cc04dac832e78",
        predictor_id="claude-baseline",
        opens=_V21,
        closes=_V23,
    ),
    CountingWindow(
        label="proc-v21",
        digest="sha256:a74ea5610425d331c2616ae8719866bf78f06ea6e1c6b111d66dfac31f2c8578",
        predictor_id="codex-baseline",
        opens=_V21,
        closes=_V23,
    ),
    CountingWindow(
        label="proc-v21",
        digest="sha256:ff9786ea91896f0f50f176c3b1de403074ccf54cbe49ba69d844d201c59d2069",
        predictor_id="gemini-baseline",
        opens=_V21,
        closes=_V23,
    ),
    CountingWindow(
        label="proc-v23",
        digest="sha256:e266abac2a7bd5d69f3b76ce27dae510b389f78e786fc7ed620c85c96165f138",
        predictor_id="claude-baseline",
        opens=_V23,
        closes=_V24,
    ),
    CountingWindow(
        label="proc-v23",
        digest="sha256:b10485508f9857df40bf900089e422926fad9d2314dc06116f01f191d79ef319",
        predictor_id="codex-baseline",
        opens=_V23,
        closes=_V24,
    ),
    CountingWindow(
        label="proc-v23",
        digest="sha256:5b3e9ae5871c082f95427257cca4e9a043830b1dd290847c28bd960c1f2327c3",
        predictor_id="gemini-baseline",
        opens=_V23,
        closes=_V24,
    ),
    CountingWindow(
        label="proc-v24",
        digest="sha256:6a8149a0555d610255146f1d61db11b392460acce6100237793364cbd270f7d4",
        predictor_id="claude-baseline",
        opens=_V24,
        closes=_V25,
    ),
    CountingWindow(
        label="proc-v24",
        digest="sha256:76886de4c60736d0541ca7743006913ed195947a5292e0db628b90833d9ed987",
        predictor_id="codex-baseline",
        opens=_V24,
        closes=_V25,
    ),
    CountingWindow(
        label="proc-v24",
        digest="sha256:b4d3cf9384ea19f0ebd20a314ded6bfb6cad288a64f969b148cf832a2a3d2f32",
        predictor_id="gemini-baseline",
        opens=_V24,
        closes=_V25,
    ),
    CountingWindow(
        label="ai-watchlist-v1",
        digest="sha256:2f02233129d28e4a4ef84ee669a3f282dd65745fbfb84724e20143654c356595",
        predictor_id="claude-trial",
        opens=_AI_WATCHLIST_V1,
    ),
    CountingWindow(
        label="ai-watchlist-v1",
        digest="sha256:db9f38bd8c1844f068fb2f4fdb16eec0646c33816390e4e7eb86cfd784872cd3",
        predictor_id="codex-trial",
        opens=_AI_WATCHLIST_V1,
        closes=_AI_WATCHLIST_V2,
    ),
    CountingWindow(
        label="ai-watchlist-v1",
        digest="sha256:18ea23c9c65685cb5a21d3203997aa1ac1f9448956b9f2afbd684841d7e4a2f6",
        predictor_id="gemini-trial",
        opens=_AI_WATCHLIST_V1,
    ),
    CountingWindow(
        label="proc-v25",
        digest="sha256:acd6b5f124c9bc40cf586649d01ec295f8f4196b965af528b5122cdcf7a4a0bf",
        predictor_id="claude-baseline",
        opens=_V25,
        closes=_V26,
    ),
    CountingWindow(
        label="proc-v25",
        digest="sha256:994ad4915108f40317402167c52801161dd00366fd94ebcc4a6b25c7729f6dfa",
        predictor_id="codex-baseline",
        opens=_V25,
        closes=_V26,
    ),
    CountingWindow(
        label="proc-v25",
        digest="sha256:bc24c73941f88f2ad756da749324af2d6a18a45f44cd6364e63a979672b8a346",
        predictor_id="gemini-baseline",
        opens=_V25,
        closes=_V26,
    ),
    CountingWindow(
        label="proc-v26",
        digest="sha256:18ec450369831a9bb4abb5bca828514c77d63c12213e59e8d09198d477b1b619",
        predictor_id="claude-baseline",
        opens=_V26,
        closes=_V27,
    ),
    CountingWindow(
        label="proc-v26",
        digest="sha256:55ec224e4a754762b5ad449ccb4efa33a72ec8d0475a7ccffb47f96f93b3f8f0",
        predictor_id="codex-baseline",
        opens=_V26,
        closes=_V27,
    ),
    CountingWindow(
        label="proc-v26",
        digest="sha256:e99894c6b05fbde2dcaa664ed2566a84eace23e83694072c8648d9922a0de7bb",
        predictor_id="gemini-baseline",
        opens=_V26,
        closes=_V27,
    ),
    CountingWindow(
        label="proc-v27",
        digest="sha256:84c0816fc2e2ab6a125fe3bc8fa036938ef7a81b02a289462080605811099945",
        predictor_id="claude-baseline",
        opens=_V27,
        closes=_V29,
    ),
    CountingWindow(
        label="proc-v27",
        digest="sha256:98ce207b16cb6c2cbdadf22051f59a0c877bbf83f49410606a596aefd7e38263",
        predictor_id="codex-baseline",
        opens=_V27,
        closes=_V28,
    ),
    CountingWindow(
        label="proc-v27",
        digest="sha256:ad5fae7b9c2f3954508dd10ccb3f98ab221c116deafc4ea9ed8afb84aad44d81",
        predictor_id="gemini-baseline",
        opens=_V27,
        closes=_V29,
    ),
    CountingWindow(
        label="proc-v28",
        digest="sha256:d1051d507959199ec740d4b4511171d18c5999e7d0fc06d18ea152d79351e153",
        predictor_id="codex-baseline",
        opens=_V28,
        closes=_V29,
    ),
    CountingWindow(
        label="ai-watchlist-v2",
        digest="sha256:252637923098f82a0f12c6bb04e87f5ea97555ce32d016118a5fe0d63d03d192",
        predictor_id="codex-trial",
        opens=_AI_WATCHLIST_V2,
    ),
    CountingWindow(
        label="proc-v29",
        digest="sha256:f785c3dd98ac5459a8ded246f97889c9f4ef12d7147ae4b0ab67c9de830ad251",
        predictor_id="claude-baseline",
        opens=_V29,
        closes=_V30,
    ),
    CountingWindow(
        label="proc-v29",
        digest="sha256:1756dad72ce8b1f7f50ca183278f10a1c29afecb9a10bee2f7317ea1e2e6db07",
        predictor_id="codex-baseline",
        opens=_V29,
        closes=_V30,
    ),
    CountingWindow(
        label="proc-v29",
        digest="sha256:3d930cd5814f5cda548674120eba85954a71d78b45ccf66ede2dee24b50b1601",
        predictor_id="gemini-baseline",
        opens=_V29,
        closes=_V30,
    ),
    CountingWindow(
        label="proc-v30",
        digest="sha256:2a09eb72fbe823d651265b824a2d17a676ece818fac72dc606f0bca3d6af4b14",
        predictor_id="claude-baseline",
        opens=_V30,
    ),
    CountingWindow(
        label="proc-v30",
        digest="sha256:8bf59c902b4540e65f79d028a59eb91d39015a02b597ca6e4df0d257a3b8f8c0",
        predictor_id="codex-baseline",
        opens=_V30,
    ),
    CountingWindow(
        label="proc-v30",
        digest="sha256:b1805712edc5894481a9adaca43f7159b8e112355ce654ffeaead5d73827b963",
        predictor_id="gemini-baseline",
        opens=_V30,
    ),
)

GOLDEN_BLESSING_LABELS = {
    "sha256:fbc0e9c364d846c5701fed0d34727d4ea7c0f002ee9337fe98f791fbb0479d13": ("proc-v8",),
    "sha256:9670e1c147a723e68534d88ec494cb2c7b7463dcf18dbadecadf3108f08383b1": ("proc-v8",),
    "sha256:dbdc90647bc81eec9b4de523188f1e46c5dcb64b5717a30da16b8886e4a6d4fe": ("proc-v8",),
    "sha256:167b7d71693168778880bf001df7e3a46c6d61d57061d8e66ecf6801d88ebd12": (
        "proc-v9",
        "proc-v10",
        "proc-v11",
        "proc-v12",
        "proc-v13",
    ),
    "sha256:18a76b9301aef6770b5c5f9965dd6fcabb2a929964a56be2151405ce878e0456": ("proc-v9",),
    "sha256:225580440df0f97970177cf3b0e8e5175d0c2fa66da329dacb7f80a875718300": ("proc-v9",),
    "sha256:a8610eecc95ddfab4763c4b2056b85e833dbe35bc9d90341fc3c90ee907261ac": (
        "proc-v10",
        "proc-v11",
        "proc-v12",
        "proc-v13",
    ),
    "sha256:6a88d3dcf20acc9908a7ca956cd62ad956d273ad8a3cf2a747beafe3955873a4": (
        "proc-v10",
        "proc-v11",
        "proc-v12",
        "proc-v13",
    ),
    "sha256:0e123d10c73cb8a03f7859c46c1f3bd621187ecb12918542fee4512f6fde36ec": ("proc-v14",),
    "sha256:0a2c019943da445c875bf3b3cbfa9dfbfcc7a3fdcf03fb84412ca0e8e45e0b30": ("proc-v14",),
    "sha256:61cb758f964fffee9d99657cc31e70042bf9bfc61fdb4912b6accac77622f1a9": ("proc-v14",),
    "sha256:ede964258702cee0803a5255106a9ddc542164c017dd5e56ce47813c8b028388": ("proc-v15",),
    "sha256:fb4db8c6b28902554a44e42078039dd467afe47bd986a4aa40ba4435307f60c0": ("proc-v15",),
    "sha256:e481306013cbb61ab29747a4eafd2d8d55c7694d196fe470ce14c78d2663310c": ("proc-v15",),
    "sha256:2c24c01085a75e5634388510595476ca4887c51bb5c4ca0d0bb348bd5c572f5c": ("proc-v16",),
    "sha256:4956b4db47514393d6455c004579fb5aec3f5ab4f37ab4765fb2ad38ef080316": ("proc-v16",),
    "sha256:829805f636d9b0baefd2fb39970ce83a430f3225384b724101975a06750c1a6c": ("proc-v16",),
    "sha256:3b78d93b3ba83aae257bfba9067e0f3dc8871b5d7e093e4a511e931bed59f8bf": (
        "proc-v17",
        "proc-v18",
        "proc-v19",
    ),
    "sha256:5c7cc4e6cce5add4d77984ca6f6413bd3e54f43d88549e373589c63d7c5e319a": (
        "proc-v17",
        "proc-v18",
        "proc-v19",
    ),
    "sha256:8966bfb25d509c1f2d11386404a14291724b8f361f6aabd38c30d059382948f9": (
        "proc-v17",
        "proc-v18",
        "proc-v19",
    ),
    "sha256:b9a5d8408b80383c6332b1000913ceb2ded3db8e2af508ed1db3a63978e59768": ("proc-v20",),
    "sha256:ce1c037ed0770c6bddf0c712206246832b212a62d537fc7e3ead95e6c67c0a8c": (
        "proc-v20",
        "proc-v21",
    ),
    "sha256:b29afb1d2d63a06932fc4d49782a2dccc6bd1a68ebfe2d3c426bbc4e627544f5": ("proc-v20",),
    "sha256:c1b452dea2e2f9a5c263428a31ed4c11f562c6ca10765b1dcfe66ff54daa733d": ("proc-v21",),
    "sha256:93dfd6b52d95a78cbc7ce722aa2230f0e8ce09716d6219c95036ca071419fee9": ("proc-v21",),
    "sha256:6d65018d24d8a3c1abbe1b600a2ec623704edc1c290e4617c1d229497badde08": (
        "proc-v22",
        "proc-v23",
    ),
    "sha256:ad4c6cc627f2c4d876bc7a2d120e732a12f9064d5ea892b2007e0868e871add5": (
        "proc-v22",
        "proc-v23",
    ),
    "sha256:71a3fe8733351fddf55686da800b6043c79ce53273e944eaa5c5e8a4df674d5a": (
        "proc-v22",
        "proc-v23",
    ),
    "sha256:ed3295d92108cc1c45ab03f10e24f469ea3705204e1f7836aee9b5524d9d5cd5": ("proc-v24",),
    "sha256:93effb84fe9a7e92cfacd6af8c11b1b43aa2ccf00ff24a8a9286acc4f5c0c022": ("proc-v24",),
    "sha256:a6a0e47c21708e4132f1e0adc246dc2b9c25ec366548be935c09bb5c0b7920bf": ("proc-v24",),
    "sha256:a13a262f8efeece0faf5e8f1909f2f38dcd2da55eb2fa3d5b911a57ed01bb0ba": ("ai-watchlist-v1",),
    "sha256:e2a74c7a57a3a95476fa3f19f6786119c39c496da72f556f097834817ca428d1": ("ai-watchlist-v1",),
    "sha256:656e90b9930605ab0c0841cdf0ee7ad4907f0512f57d2daaef57a0678ccd8cb7": ("ai-watchlist-v1",),
    "sha256:505815713ba9c65e7522555cf6fb773a7a31aa3448a9d3cadd6372f115a32507": ("proc-v25",),
    "sha256:b51dacbe455348ffa4f1f54ef7627a91a9e6f0839cf9b2ea786d1e7824391a98": ("proc-v25",),
    "sha256:04953a53b2103489a42e5b040f12b0a05b6d6ad471f0715d07101cd80cfe382e": ("proc-v25",),
    "sha256:2280693e4c8a0ac577ff9753ad9c47d36c190e98158028da96a4d7d9af5d02f3": ("proc-v26",),
    "sha256:cd5c6c02e5ce9b3663345f372b71c5d73a8f9324357a189f9ec7e67d87bda295": ("proc-v26",),
    "sha256:ebcdf1535837af5f1e52aa25f810a0da25709c285a9d43b6d535077442570c3d": ("proc-v26",),
    "sha256:851a7742730bc9726a9238f8f442558880ca03a3e3be2308791c7d32d33e4165": ("proc-v27",),
    "sha256:3213d55c4c4170d920defc3e6ae09b40d19dd9227f840eaaafda6c38e06baf2d": ("proc-v27",),
    "sha256:31d0cf922cc8e4ab94beadb22dd680654363556d3535a567bc3750a2330ddc5f": ("proc-v27",),
    "sha256:935bf23880d464612bfa837e92e7a3f52b53bad58cb1a8b424b684eb4e9f09b6": (
        "proc-v28",
        "proc-v29",
        "proc-v30",
    ),
    "sha256:39c025303e37997bda7ec1b3a504cea03bebdf4df9050dd66abc286b3cfb5305": (
        "proc-v28",
        "proc-v29",
        "proc-v30",
    ),
    "sha256:78a32575cc610eb1804c6f59df2fd1f5a53eb18b0f64eba6d42b9f612c43a031": (
        "proc-v28",
        "proc-v29",
        "proc-v30",
    ),
    "sha256:b1f1f9e7245150c16b03ee71cde97cda2b3a886c34d05d7d8226d5b4a43eacb9": ("ai-watchlist-v2",),
    "sha256:0499bed8e94cd689ad7b0372fd480a995fe5cacfe10c26c1bd8cc7001db78077": ("ai-watchlist-v2",),
    "sha256:83cd084deac2b9b3ecd0cc179c0085710bc58a06e5426fd3f3b82cecd44c0dd3": ("ai-watchlist-v2",),
    "sha256:e99089a40bdaefec535ded10dc11d22993cf98e8a3d8045274f16bc5c942b55c": ("proc-v31",),
    "sha256:619fcb221047c6b25ba5361720d8d40260f657a7f412ce0662f8cbfe51efb72e": ("proc-v31",),
    "sha256:8a30d52b9a590f88dadf7e42c8255f658eff720c3ee6fa871fec8e612dbcec42": ("proc-v31",),
}

_SCRUB_0921 = "a2f84f2eedb4e3b3dcc222522a55b8a93ae1eff0"
_PROMOTION_0929 = "adccd9c427be6e1dd4b43d92b2472d7d21fd8d24"
_PROMOTION_1001 = "b09c2d0bbe9a3f0fb8c38ac8b077e1d29d73020b"
_PROMOTION_1003 = "41d003e28da4232d772031bf142a773afea52ff5"
_PROMOTION_1010 = "6460e93061a0f4d6a06c14b5b1526346aba7a353"
_PROMOTION_1011_2 = "c432a95a9073bcae6651eb6b75fddd30aefbd8d8"
_PROMOTION_1016 = "1c1cd1f257e1bcbcd4f5339173fff2dab68ed317"
_PROMOTION_1018 = "dbb042ca4bd6b6d6f4fcb1f02e0d175ac76d0f2c"
_PROMOTION_1020 = "7d4f2c6c58e01b22f17adb850b5203418f71925e"
_PROMOTION_1022 = "76323ef6e884a97d42fbd41aac078312d7b4e167"
_SR: BoundaryReach = "self-represented dockets"

GOLDEN_BOUNDARIES = (
    HarnessBoundary(
        "pro-se-document-scrub",
        _SCRUB_0921,
        datetime(2026, 9, 21, 18, 1, 19, tzinfo=UTC),
        None,
        _SR,
    ),
    HarnessBoundary(
        "scrub-ocr-and-served-values",
        _PROMOTION_0929,
        datetime(2026, 9, 29, 23, 30, 38, tzinfo=UTC),
        None,
        _SR,
    ),
    HarnessBoundary(
        "pro-se-snapshot-scrub",
        _PROMOTION_0929,
        datetime(2026, 9, 29, 23, 30, 38, tzinfo=UTC),
        None,
        _SR,
    ),
    HarnessBoundary(
        "scrub-pro-se-respondent",
        _PROMOTION_1001,
        datetime(2026, 10, 1, 16, 15, 45, tzinfo=UTC),
        None,
        _SR,
    ),
    HarnessBoundary(
        "scrub-pro-se-amicus",
        _PROMOTION_1001,
        datetime(2026, 10, 1, 16, 15, 45, tzinfo=UTC),
        None,
        _SR,
    ),
    HarnessBoundary(
        "scrub-in-re-self-filer",
        _PROMOTION_1003,
        datetime(2026, 10, 3, 19, 8, 49, tzinfo=UTC),
        None,
        _SR,
    ),
    HarnessBoundary(
        "scrub-titled-joinder-self-filer",
        _PROMOTION_1003,
        datetime(2026, 10, 3, 19, 8, 49, tzinfo=UTC),
        None,
        _SR,
    ),
    HarnessBoundary(
        "merits-brief-spellings-consolidated-lead",
        _PROMOTION_1003,
        datetime(2026, 10, 3, 19, 8, 49, tzinfo=UTC),
        None,
        "granted dockets",
        gradual=True,
    ),
    HarnessBoundary(
        "predict-cell-record-hide",
        _PROMOTION_1010,
        datetime(2026, 10, 11, 0, 12, 2, tzinfo=UTC),
        _CODEX_AND_GEMINI,
        "all",
    ),
    HarnessBoundary(
        "widened-document-kinds-freshness",
        _PROMOTION_1010,
        datetime(2026, 10, 11, 0, 12, 2, tzinfo=UTC),
        _CODEX_AND_GEMINI,
        "all",
        gradual=True,
    ),
    HarnessBoundary(
        "replay-moment-cut",
        _PROMOTION_1010,
        datetime(2026, 10, 11, 0, 12, 2, tzinfo=UTC),
        _CODEX_AND_GEMINI,
        "replay cells",
    ),
    HarnessBoundary(
        "merits-brief-partial-support",
        _PROMOTION_1011_2,
        datetime(2026, 10, 11, 23, 41, 22, tzinfo=UTC),
        None,
        "granted dockets",
        gradual=True,
    ),
    HarnessBoundary(
        "scrub-withheld-petitioner-block",
        _PROMOTION_1016,
        datetime(2026, 10, 16, 20, 17, 17, tzinfo=UTC),
        None,
        _SR,
    ),
    HarnessBoundary(
        "single-entry-trigger-placement",
        _PROMOTION_1016,
        datetime(2026, 10, 16, 20, 17, 17, tzinfo=UTC),
        None,
        "all",
    ),
    HarnessBoundary(
        "query-clock-prior-last-pull-mask",
        _PROMOTION_1016,
        datetime(2026, 10, 16, 20, 17, 17, tzinfo=UTC),
        None,
        "all",
    ),
    HarnessBoundary(
        "scrub-scanned-caption-residuals",
        _PROMOTION_1018,
        datetime(2026, 10, 18, 1, 6, 13, tzinfo=UTC),
        None,
        _SR,
    ),
    HarnessBoundary(
        "interim-pool-one-row-per-number",
        _PROMOTION_1018,
        datetime(2026, 10, 18, 1, 6, 13, tzinfo=UTC),
        None,
        "all",
        gradual=True,
    ),
    HarnessBoundary("scrub-ohio-reporter-citation", _PROMOTION_1020, _V10, None, _SR),
    HarnessBoundary(
        "merits-judgment-parser-summary-ruling-consolidated",
        _PROMOTION_1020,
        _V10,
        None,
        "granted dockets",
        gradual=True,
    ),
    HarnessBoundary(
        "cert-exit-guard-and-plural-nouns", _PROMOTION_1020, _V10, None, "all", gradual=True
    ),
    HarnessBoundary(
        "direct-appeal-plenary-review-grant", _PROMOTION_1020, _V10, None, "all", gradual=True
    ),
    HarnessBoundary(
        "merits-brief-confession-of-error",
        _PROMOTION_1022,
        datetime(2026, 10, 22, 22, 40, 22, tzinfo=UTC),
        None,
        "granted dockets",
        gradual=True,
    ),
    HarnessBoundary(
        "vide-related-dockets",
        _PROMOTION_1022,
        datetime(2026, 10, 22, 22, 40, 22, tzinfo=UTC),
        None,
        "all",
    ),
)


#: The merges the golden values above were stamped by. A label's instants are
#: stamped on `main` by its carrying merge, in a commit that may touch nothing
#: but the registry and the freeze record, so until a `staging` commit extends
#: the goldens the constants are compared as they read with every instant a
#: later merge stamped put back to pending: each known row still compares
#: exactly, and only rows a carrying merge has stamped since are let through.
_GOLDEN_MERGES = frozenset(
    {
        "545e26e2b753ac79701a4fd638689a8d48654bce",
        "6460e93061a0f4d6a06c14b5b1526346aba7a353",
        "7d4f2c6c58e01b22f17adb850b5203418f71925e",
        "fd98eda9327806f1a0eed032377e05e480c6c33e",
        "51cca3cb5eab4d7fa8ab3701f1dbae103d1a00c0",
        "728efab06a9ad44bf39523c7181827d4eade70de",
        "116bd569e4d44e5d9ff2878bce34b4b903f206ba",
        "a3b2daec8ba19b6c3b3aecb9316bd62c15d568df",
        "d8569e75e00e3500f6484884884a95f21d73c83a",
        "9b1139f042258266a54bed4fd1b3d74948cfb2ae",
        "356dbdd2b9cb74025c0510cb7a1e6df2663c0701",
        "18f62b8a75dd215cf50ab897f30bc5f757f00f8c",
        "bdc22126251ba1ef016a647715c93e1374806844",
        "b1cdb7c5805de5507155a573fb51210c31b97746",
        "f6441bcdaf6e8c8bc364c2f6048aa8c54c800af5",
        "049afb2f5f2eb448773ed20f83b3d2f55e2428d4",
        "3482e88e7e4dbdfe7c85cc985032254893d8d94b",
        "e9079ccb3219d1d402780b5a1bfde116166d6808",
        "faea49f11d6553807fac3e271a9cd31040710d40",
        "57635dfb6302fd2262e54b1e895918ba0bf64cfb",
        "6dfeff0042541dc80a692927643d7feef658fa19",
        "bcff317208bb333c2cfa9502084d5ccbe2da392a",
        "5638148c74478a48953c3263ebae07db01b7c010",
        "faaf6b93ccc84cc6e2659ba909473d6528b20f4e",
        "cf78c31c4d7416b9adac14cf633575d0a8384b2d",
    }
)


def _unstamped(node: Any) -> Any:
    if isinstance(node, dict):
        if set(node) == {"at", "merge", "source"} and node["merge"] not in _GOLDEN_MERGES:
            return {"at": None, "merge": None, "source": "merge"}
        return {key: _unstamped(value) for key, value in node.items()}
    if isinstance(node, list):
        return [_unstamped(value) for value in node]
    return node


def _as_the_goldens_know_it() -> ProcessRegistry:
    raw = json.loads(_REGISTRY_FILE.read_text(encoding="utf-8"))
    rows = {key: _unstamped(raw[key]) for key in ("labels", "blessings", "windows")}
    return load_process_registry(
        json.dumps({**raw, **rows}), current_label=process_version.CURRENT_PROCESS_LABEL
    )


def test_the_bless_map_reproduces_its_golden_values_in_order() -> None:
    assert isinstance(FROZEN_PROCESS_DIGESTS, MappingProxyType)
    known = bless_moments(_as_the_goldens_know_it())
    assert list(known.items()) == list(GOLDEN_DIGESTS.items())
    assert all(
        FROZEN_PROCESS_DIGESTS[digest] == moment for digest, moment in GOLDEN_DIGESTS.items()
    )
    assert all(moment.tzinfo is UTC for moment in FROZEN_PROCESS_DIGESTS.values())


def test_the_counting_instant_reproduces_its_golden_value() -> None:
    assert counting_instant(_as_the_goldens_know_it()) == _V30
    assert FROZEN_SINCE is not None and FROZEN_SINCE.tzinfo is UTC
    assert FROZEN_SINCE >= _V30


def test_the_counting_windows_reproduce_their_golden_values_in_order() -> None:
    assert isinstance(COUNTING_WINDOWS, tuple)
    known = registered_windows(_as_the_goldens_know_it())
    assert known == GOLDEN_WINDOWS
    assert repr(known) == repr(GOLDEN_WINDOWS)


def test_the_blessing_labels_reproduce_their_golden_values_in_order() -> None:
    assert isinstance(EVALUATE_BLESSING_LABELS, MappingProxyType)
    assert list(EVALUATE_BLESSING_LABELS.items()) == list(GOLDEN_BLESSING_LABELS.items())


def test_the_harness_boundaries_reproduce_their_golden_values_in_order() -> None:
    assert isinstance(HARNESS_BOUNDARIES, tuple)
    pinned = HARNESS_BOUNDARIES[: len(GOLDEN_BOUNDARIES)]
    assert pinned == GOLDEN_BOUNDARIES
    assert repr(pinned) == repr(GOLDEN_BOUNDARIES)


def test_the_committed_registry_round_trips_through_its_model() -> None:
    raw = json.loads(_REGISTRY_FILE.read_text(encoding="utf-8"))
    registry = ProcessRegistry.model_validate(raw)
    assert json.loads(registry.model_dump_json()) == json.loads(
        ProcessRegistry.model_validate_json(registry.model_dump_json()).model_dump_json()
    )
    assert registry == load_process_registry()


def test_the_boundary_reach_vocabulary_is_one_vocabulary() -> None:
    assert get_args(BoundaryReach.__value__) == get_args(RegistryBoundaryReach)


def test_a_half_pending_instant_is_refused() -> None:
    """An instant is pending only with both `at` and `merge` null; one alone is refused."""
    raw = _raw()
    raw["labels"][-1]["since"]["merge"] = None
    with pytest.raises(ValueError, match="together, or neither"):
        load_process_registry(json.dumps(raw))


def test_a_carried_label_cannot_go_back_to_pending() -> None:
    """Only the label a PR registers may be pending; a carried one keeps its stamp."""
    raw = json.loads(_REGISTRY_FILE.read_text(encoding="utf-8"))
    raw["labels"][0]["since"] = {"at": None, "merge": None, "source": "merge"}
    with pytest.raises(ValueError, match="may be pending"):
        load_process_registry(json.dumps(raw))


def test_a_registry_instant_off_utc_is_refused() -> None:
    raw = json.loads(_REGISTRY_FILE.read_text(encoding="utf-8"))
    raw["labels"][-1]["since"]["at"] = "2026-10-11T08:00:00-04:00"
    with pytest.raises(ValueError, match="UTC"):
        load_process_registry(json.dumps(raw))


def test_the_registry_is_the_single_source_of_the_freeze_constants() -> None:
    """No freeze instant, digest or boundary SHA is spelled in the module itself."""
    source = _SRC.read_text(encoding="utf-8")
    code = "\n".join(line for line in source.splitlines() if not line.lstrip().startswith("#"))
    assert not re.search(r"datetime\(\s*20\d\d,", code), "a dated literal outside the registry"
    for digest in (*GOLDEN_DIGESTS, *GOLDEN_BLESSING_LABELS, *(w.digest for w in GOLDEN_WINDOWS)):
        assert digest not in code, digest
    for boundary in GOLDEN_BOUNDARIES:
        assert boundary.merge not in code, boundary.name


def _stamped(node: Any, at: str) -> Any:
    """``node`` with every pending instant stamped ``at``, as a carrying merge would."""
    if isinstance(node, dict):
        if node.get("at", "") is None and node.get("merge", "") is None:
            return {**node, "at": at, "merge": "f" * 40}
        return {key: _stamped(value, at) for key, value in node.items()}
    if isinstance(node, list):
        return [_stamped(value, at) for value in node]
    return node


def _raw() -> dict[str, Any]:
    """The committed registry with any pending rows stamped, so a mutation is its only fault."""
    loaded: dict[str, Any] = json.loads(_REGISTRY_FILE.read_text(encoding="utf-8"))
    carried = max(entry["since"]["at"] for entry in loaded["labels"] if entry["since"]["at"])
    after = datetime.fromisoformat(carried) + timedelta(hours=1)
    stamped: dict[str, Any] = _stamped(loaded, after.strftime("%Y-%m-%dT%H:%M:%SZ"))
    return stamped


@pytest.mark.parametrize(
    ("mutate", "match"),
    [
        (
            lambda r: r["labels"].remove(
                next(
                    row
                    for row in r["labels"]
                    if row["label"] == process_version.CURRENT_PROCESS_LABEL
                )
            ),
            f"no label row for {process_version.CURRENT_PROCESS_LABEL}",
        ),
        (lambda r: r["labels"].append(r["labels"][0]), "a label has two rows"),
        (lambda r: r["blessings"].append(r["blessings"][0]), "a digest is blessed twice"),
        (lambda r: r["blessings"][0].update(label="proc-v7"), "proc-v7 has no label row"),
        (lambda r: r["windows"][1].update(label="proc-v7"), "proc-v7 has no label row"),
        (
            lambda r: r["windows"][1]["opens"].update(at="2026-09-17T00:00:00Z"),
            "does not open at its label's counting instant",
        ),
        (
            lambda r: r["windows"][0]["closes"].update(at="2026-10-12T00:00:00Z"),
            "closes off every counting instant of its population",
        ),
    ],
    ids=[
        "no-current-label",
        "duplicate-label",
        "duplicate-blessing",
        "blessing-unknown-label",
        "window-unknown-label",
        "window-off-its-since",
        "close-off-every-since",
    ],
)
def test_an_inconsistent_registry_is_refused(mutate: Any, match: str) -> None:
    raw = _raw()
    mutate(raw)
    with pytest.raises(ValueError, match=match):
        load_process_registry(json.dumps(raw))


@pytest.mark.parametrize(
    ("mutate", "match"),
    [
        (lambda r: r["windows"][0].update(revoked_at="2026-10-12T00:00:00"), "revocation is UTC"),
        (
            lambda r: r["windows"][0].update(revoked_at="2026-10-12T00:00:00-04:00"),
            "revocation is UTC",
        ),
        (lambda r: r["harness_boundaries"][0].update(at="2026-09-21T18:01:19"), "boundary time"),
        (
            lambda r: r["harness_boundaries"][0].update(at="2026-09-21T14:01:19-04:00"),
            "boundary time",
        ),
    ],
    ids=["naive-revocation", "offset-revocation", "naive-boundary", "offset-boundary"],
)
def test_a_registry_datetime_off_utc_is_refused(mutate: Any, match: str) -> None:
    raw = _raw()
    mutate(raw)
    with pytest.raises(ValueError, match=match):
        load_process_registry(json.dumps(raw))


def _committed_at(sha: str) -> datetime:
    """``sha``'s committer time from this checkout's history, or skip where it is absent."""
    repo = _SRC.parents[2]
    shallow = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--is-shallow-repository"],
        capture_output=True,
        text=True,
        check=False,
    )
    if shallow.returncode != 0:
        pytest.skip("not a git checkout, so no merge's committer time is readable")
    if shallow.stdout.strip() == "true":
        pytest.skip("a shallow checkout lacks the merges the registry is audited against")
    found = subprocess.run(
        ["git", "-C", str(repo), "log", "-1", "--format=%cI", sha],
        capture_output=True,
        text=True,
        check=False,
    )
    if found.returncode != 0 or not found.stdout.strip():
        pytest.skip(f"{sha} is not in this checkout's history")
    return datetime.fromisoformat(found.stdout.strip())


def _registered_instants() -> list[tuple[str, Any]]:
    registry = load_process_registry()
    instants: list[tuple[str, Any]] = [(f"since {e.label}", e.since) for e in registry.labels]
    instants += [(f"blessed {b.actor_id}", b.blessed) for b in registry.blessings]
    for w in registry.windows:
        instants.append((f"opens {w.label} {w.predictor_id}", w.opens))
        if w.closes is not None:
            instants.append((f"closes {w.label} {w.predictor_id}", w.closes))
    return instants


@pytest.mark.parametrize(
    "instant", [i for _, i in _registered_instants()], ids=[n for n, _ in _registered_instants()]
)
def test_every_instant_is_audited_against_its_merge(instant: Any) -> None:
    """A ``merge`` instant is its merge's committer time; a ``hand`` one is at or after it."""
    if instant.pending:
        pytest.skip("pending: no merge has carried it yet, so there is nothing to audit")
    committed = _committed_at(instant.merge)
    if instant.source == "merge":
        assert instant.at == committed
    else:
        assert instant.at >= committed


@pytest.mark.parametrize("boundary", GOLDEN_BOUNDARIES, ids=[b.name for b in GOLDEN_BOUNDARIES])
def test_every_boundary_time_is_its_merge_s_committer_time(boundary: HarnessBoundary) -> None:
    assert boundary.at == _committed_at(boundary.merge)
