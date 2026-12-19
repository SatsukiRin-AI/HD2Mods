from __future__ import annotations

import json
import re


class LuaTableParser:
    """Parse the data-only Lua tables emitted by the IAS SDK."""

    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.decoder = json.JSONDecoder()

    def skip(self) -> None:
        while self.pos < len(self.text) and self.text[self.pos].isspace():
            self.pos += 1

    def peek(self, value: str) -> bool:
        self.skip()
        return self.text.startswith(value, self.pos)

    def expect(self, value: str) -> None:
        self.skip()
        if not self.text.startswith(value, self.pos):
            raise ValueError(f"Expected {value!r} at {self.pos}: {self.text[self.pos:self.pos + 80]!r}")
        self.pos += len(value)

    def parse(self):
        self.skip()
        value = self.parse_value()
        self.skip()
        if self.pos != len(self.text):
            raise ValueError(f"Trailing Lua data at {self.pos}: {self.text[self.pos:self.pos + 80]!r}")
        return value

    def parse_value(self):
        self.skip()
        if self.pos >= len(self.text):
            raise ValueError("Unexpected end of Lua table")
        char = self.text[self.pos]
        if char == "{":
            return self.parse_table()
        if char == '"':
            return self.decoder.raw_decode(self.text, self.pos)[0] if False else self.parse_string()
        for literal, value in (("true", True), ("false", False), ("nil", None)):
            if self.text.startswith(literal, self.pos):
                self.pos += len(literal)
                return value
        match = re.match(r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?", self.text[self.pos:])
        if match:
            token = match.group(0)
            self.pos += len(token)
            return float(token) if any(char in token for char in ".eE") else int(token)
        raise ValueError(f"Unsupported Lua value at {self.pos}: {self.text[self.pos:self.pos + 80]!r}")

    def parse_string(self) -> str:
        value, end = self.decoder.raw_decode(self.text, self.pos)
        self.pos = end
        return value

    def parse_table(self):
        self.expect("{")
        keyed = {}
        positional = []
        self.skip()
        if self.peek("}"):
            self.expect("}")
            return {}
        while True:
            self.skip()
            if self.peek("["):
                self.expect("[")
                key = self.parse_value()
                self.expect("]")
                self.expect("=")
                keyed[key] = self.parse_value()
            else:
                positional.append(self.parse_value())
            self.skip()
            if self.peek(","):
                self.expect(",")
                self.skip()
                if self.peek("}"):
                    self.expect("}")
                    break
                continue
            self.expect("}")
            break
        if keyed and positional:
            keyed.update({index + 1: value for index, value in enumerate(positional)})
            return keyed
        return keyed if keyed else positional


def loads(text: str):
    return LuaTableParser(text).parse()
