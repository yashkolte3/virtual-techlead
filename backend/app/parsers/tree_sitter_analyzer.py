"""Tree-sitter based code analyzer.

Extracts structural information (functions, classes, imports) from source files
using tree-sitter grammars. Reduces LLM costs by ~70-80% via local parsing.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class ExtractedFunction:
    name: str
    file_path: str
    start_line: int
    end_line: int
    docstring: str = ""
    parameters: list[str] = field(default_factory=list)
    decorators: list[str] = field(default_factory=list)
    is_method: bool = False
    parent_class: str | None = None


@dataclass
class ExtractedClass:
    name: str
    file_path: str
    start_line: int
    end_line: int
    docstring: str = ""
    base_classes: list[str] = field(default_factory=list)
    decorators: list[str] = field(default_factory=list)
    methods: list[ExtractedFunction] = field(default_factory=list)


@dataclass
class ExtractedImport:
    module: str
    names: list[str] = field(default_factory=list)
    is_relative: bool = False
    alias: str | None = None

    @property
    def display(self) -> str:
        if self.names:
            return f"from {self.module} import {', '.join(self.names)}"
        return f"import {self.module}"


@dataclass
class FileAnalysis:
    file_path: str
    language: str
    functions: list[ExtractedFunction] = field(default_factory=list)
    classes: list[ExtractedClass] = field(default_factory=list)
    imports: list[ExtractedImport] = field(default_factory=list)
    line_count: int = 0
    has_errors: bool = False


# Language detection map (extension -> language key)
EXTENSION_MAP: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".rb": "ruby",
    ".cpp": "cpp",
    ".c": "c",
    ".cs": "csharp",
    ".php": "php",
}


def detect_language(file_path: str) -> str | None:
    """Detect programming language from file extension."""
    ext = Path(file_path).suffix.lower()
    return EXTENSION_MAP.get(ext)


class TreeSitterAnalyzer:
    """Analyze source files using tree-sitter for structural extraction."""

    def __init__(self) -> None:
        self._parsers: dict[str, object] = {}
        self._available_languages: set[str] = set()
        self._init_parsers()

    def _init_parsers(self) -> None:
        """Lazily initialize available tree-sitter parsers."""
        try:
            import tree_sitter_python  # noqa: F401
            self._available_languages.add("python")
        except ImportError:
            logger.debug("tree-sitter-python not available")

        try:
            import tree_sitter_javascript  # noqa: F401
            self._available_languages.add("javascript")
        except ImportError:
            logger.debug("tree-sitter-javascript not available")

        try:
            import tree_sitter_typescript  # noqa: F401
            self._available_languages.add("typescript")
        except ImportError:
            logger.debug("tree-sitter-typescript not available")

    def _get_parser(self, language: str):
        """Get or create a tree-sitter parser for the given language."""
        if language in self._parsers:
            return self._parsers[language]

        if language not in self._available_languages:
            return None

        try:
            from tree_sitter import Language, Parser

            if language == "python":
                import tree_sitter_python as tslang
            elif language == "javascript":
                import tree_sitter_javascript as tslang
            elif language == "typescript":
                import tree_sitter_typescript as tslang
                # typescript module provides both typescript and tsx
                tslang = tslang.language_typescript()  # type: ignore
            else:
                return None

            lang = Language(tslang.language() if hasattr(tslang, 'language') else tslang)
            parser = Parser(lang)
            self._parsers[language] = parser
            return parser
        except Exception as e:
            logger.warning(f"Failed to create parser for {language}: {e}")
            return None

    @property
    def supported_languages(self) -> set[str]:
        return set(self._available_languages)

    def analyze_file(self, file_path: str, source_code: str) -> FileAnalysis:
        """Analyze a single source file and extract structural information."""
        language = detect_language(file_path)
        if not language:
            return FileAnalysis(
                file_path=file_path,
                language="unknown",
                line_count=source_code.count("\n") + 1,
            )

        parser = self._get_parser(language)
        if not parser:
            return FileAnalysis(
                file_path=file_path,
                language=language,
                line_count=source_code.count("\n") + 1,
            )

        try:
            tree = parser.parse(source_code.encode("utf-8"))
            root = tree.root_node

            analysis = FileAnalysis(
                file_path=file_path,
                language=language,
                line_count=source_code.count("\n") + 1,
                has_errors=root.has_error,
            )

            if language == "python":
                self._extract_python(root, analysis)
            elif language in ("javascript", "typescript"):
                self._extract_js_ts(root, analysis)

            return analysis
        except Exception as e:
            logger.warning(f"Tree-sitter analysis failed for {file_path}: {e}")
            return FileAnalysis(
                file_path=file_path,
                language=language,
                line_count=source_code.count("\n") + 1,
                has_errors=True,
            )

    def analyze_files(self, files: dict[str, str]) -> list[FileAnalysis]:
        """Analyze multiple files. Input: {file_path: source_code}."""
        return [self.analyze_file(path, code) for path, code in files.items()]

    # ------------------------------------------------------------------
    # Python extraction
    # ------------------------------------------------------------------

    def _extract_python(self, root, analysis: FileAnalysis) -> None:
        """Extract Python structures from tree-sitter AST."""
        for node in self._walk(root):
            if node.type == "import_statement":
                self._extract_python_import(node, analysis)
            elif node.type == "import_from_statement":
                self._extract_python_from_import(node, analysis)
            elif node.type == "class_definition":
                self._extract_python_class(node, analysis)
            elif node.type == "function_definition" and self._is_top_level(node):
                func = self._extract_python_function(node, analysis.file_path)
                if func:
                    analysis.functions.append(func)

    def _extract_python_import(self, node, analysis: FileAnalysis) -> None:
        for child in node.children:
            if child.type == "dotted_name":
                analysis.imports.append(ExtractedImport(module=child.text.decode("utf-8")))
            elif child.type == "aliased_import":
                name_node = child.child_by_field_name("name")
                alias_node = child.child_by_field_name("alias")
                if name_node:
                    analysis.imports.append(ExtractedImport(
                        module=name_node.text.decode("utf-8"),
                        alias=alias_node.text.decode("utf-8") if alias_node else None,
                    ))

    def _extract_python_from_import(self, node, analysis: FileAnalysis) -> None:
        module_node = node.child_by_field_name("module_name")
        module = module_node.text.decode("utf-8") if module_node else ""
        is_relative = any(c.type == "relative_import" for c in node.children)

        names: list[str] = []
        for child in node.children:
            if child.type == "dotted_name" and child != module_node:
                names.append(child.text.decode("utf-8"))
            elif child.type == "import_prefix":
                continue

        # Handle wildcard
        if any(c.type == "wildcard_import" for c in node.children):
            names.append("*")

        analysis.imports.append(ExtractedImport(
            module=module,
            names=names,
            is_relative=is_relative,
        ))

    def _extract_python_class(self, node, analysis: FileAnalysis) -> None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return

        name = name_node.text.decode("utf-8")

        # Base classes
        bases: list[str] = []
        args_node = node.child_by_field_name("superclasses")
        if args_node:
            for arg in args_node.children:
                if arg.type in ("identifier", "dotted_name", "attribute"):
                    bases.append(arg.text.decode("utf-8"))

        # Decorators
        decorators = self._extract_python_decorators(node)

        # Docstring
        docstring = self._extract_python_docstring(node)

        cls = ExtractedClass(
            name=name,
            file_path=analysis.file_path,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            docstring=docstring,
            base_classes=bases,
            decorators=decorators,
        )

        # Extract methods
        body = node.child_by_field_name("body")
        if body:
            for child in body.children:
                if child.type == "function_definition":
                    method = self._extract_python_function(child, analysis.file_path)
                    if method:
                        method.is_method = True
                        method.parent_class = name
                        cls.methods.append(method)

        analysis.classes.append(cls)

    def _extract_python_function(self, node, file_path: str) -> ExtractedFunction | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None

        name = name_node.text.decode("utf-8")
        params: list[str] = []

        params_node = node.child_by_field_name("parameters")
        if params_node:
            for param in params_node.children:
                if param.type in ("identifier", "typed_parameter", "default_parameter"):
                    param_name = param.text.decode("utf-8").split(":")[0].split("=")[0].strip()
                    if param_name not in ("self", "cls"):
                        params.append(param_name)

        decorators = self._extract_python_decorators(node)
        docstring = self._extract_python_docstring(node)

        return ExtractedFunction(
            name=name,
            file_path=file_path,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            docstring=docstring,
            parameters=params,
            decorators=decorators,
        )

    def _extract_python_decorators(self, node) -> list[str]:
        decorators: list[str] = []
        # In tree-sitter python grammar, decorators are siblings before the definition
        if node.parent:
            for sibling in node.parent.children:
                if sibling == node:
                    break
                if sibling.type == "decorator":
                    decorators.append(sibling.text.decode("utf-8").lstrip("@"))
        return decorators

    def _extract_python_docstring(self, node) -> str:
        body = node.child_by_field_name("body")
        if not body or not body.children:
            return ""

        first_child = body.children[0]
        if first_child.type == "expression_statement":
            expr = first_child.children[0] if first_child.children else None
            if expr and expr.type == "string":
                text = expr.text.decode("utf-8")
                # Strip triple quotes
                for quote in ('"""', "'''"):
                    if text.startswith(quote) and text.endswith(quote):
                        return text[3:-3].strip()
        return ""

    # ------------------------------------------------------------------
    # JavaScript / TypeScript extraction
    # ------------------------------------------------------------------

    def _extract_js_ts(self, root, analysis: FileAnalysis) -> None:
        for node in self._walk(root):
            if node.type == "import_statement":
                self._extract_js_import(node, analysis)
            elif node.type == "class_declaration":
                self._extract_js_class(node, analysis)
            elif node.type in ("function_declaration", "lexical_declaration", "export_statement"):
                self._extract_js_function(node, analysis)

    def _extract_js_import(self, node, analysis: FileAnalysis) -> None:
        source_node = node.child_by_field_name("source")
        if not source_node:
            return
        module = source_node.text.decode("utf-8").strip("'\"")

        names: list[str] = []
        for child in self._walk(node):
            if child.type == "import_specifier":
                name_node = child.child_by_field_name("name")
                if name_node:
                    names.append(name_node.text.decode("utf-8"))
            elif child.type == "identifier" and child.parent and child.parent.type == "import_clause":
                names.append(child.text.decode("utf-8"))
            elif child.type == "namespace_import":
                alias_node = child.child_by_field_name("name") or (child.children[-1] if child.children else None)
                if alias_node:
                    names.append(f"* as {alias_node.text.decode('utf-8')}")

        analysis.imports.append(ExtractedImport(module=module, names=names))

    def _extract_js_class(self, node, analysis: FileAnalysis) -> None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return

        name = name_node.text.decode("utf-8")
        bases: list[str] = []

        heritage = node.child_by_field_name("heritage")
        if heritage:
            for child in heritage.children:
                if child.type in ("identifier", "member_expression"):
                    bases.append(child.text.decode("utf-8"))

        cls = ExtractedClass(
            name=name,
            file_path=analysis.file_path,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            base_classes=bases,
        )

        # Methods
        body = node.child_by_field_name("body")
        if body:
            for child in body.children:
                if child.type in ("method_definition", "public_field_definition"):
                    method_name_node = child.child_by_field_name("name")
                    if method_name_node:
                        method = ExtractedFunction(
                            name=method_name_node.text.decode("utf-8"),
                            file_path=analysis.file_path,
                            start_line=child.start_point[0] + 1,
                            end_line=child.end_point[0] + 1,
                            is_method=True,
                            parent_class=name,
                        )
                        cls.methods.append(method)

        analysis.classes.append(cls)

    def _extract_js_function(self, node, analysis: FileAnalysis) -> None:
        if node.type == "function_declaration":
            name_node = node.child_by_field_name("name")
            if name_node:
                analysis.functions.append(ExtractedFunction(
                    name=name_node.text.decode("utf-8"),
                    file_path=analysis.file_path,
                    start_line=node.start_point[0] + 1,
                    end_line=node.end_point[0] + 1,
                ))
        elif node.type in ("lexical_declaration", "export_statement"):
            # Arrow functions / const fn = () => {} / export function
            for child in node.children:
                if child.type == "function_declaration":
                    self._extract_js_function(child, analysis)
                elif child.type == "variable_declarator":
                    var_name = child.child_by_field_name("name")
                    value = child.child_by_field_name("value")
                    if var_name and value and value.type in ("arrow_function", "function"):
                        analysis.functions.append(ExtractedFunction(
                            name=var_name.text.decode("utf-8"),
                            file_path=analysis.file_path,
                            start_line=node.start_point[0] + 1,
                            end_line=node.end_point[0] + 1,
                        ))
                elif child.type == "lexical_declaration":
                    self._extract_js_function(child, analysis)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _walk(node):
        """Iterate direct children of a node (non-recursive for top-level scanning)."""
        for child in node.children:
            yield child

    @staticmethod
    def _is_top_level(node) -> bool:
        parent = node.parent
        return parent is not None and parent.type in ("module", "program")
