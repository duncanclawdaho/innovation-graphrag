#!/usr/bin/env python3
from __future__ import annotations

import json

from innovation_graphrag.runs.simple_v1_topic import execute_simple_topic_run


if __name__ == "__main__":
    result = execute_simple_topic_run()
    print(json.dumps(result.__dict__, indent=2))
