"""
Smoke test suite for ruledwdl Python engine.
Run with: python3 -m unittest discover -s tests
"""

import unittest
from ruledwdl import (
    render,
    parse_layers,
    resolve_str,
    resolve_path,
    expand_scoped_vars,
    normalize_registry,
    compile_component_rules,
    WDLDomTree,
)


class TestRuledWDLPython(unittest.TestCase):

    def test_layers_parser_deindentation(self):
        # 1) < operator de-indents
        ast = parse_layers("header>div.container>h1+p<div.banner")
        header = ast[0]
        container = header["children"][0]
        banner = header["children"][1]
        self.assertEqual(header["tag"], "header")
        self.assertIn("container", container["classes"])
        self.assertEqual(len(container["children"]), 2)
        self.assertIn("banner", banner["classes"])

        # 2) << operator de-indents multiple levels
        ast_multi = parse_layers("div.shell>main>article>h1<<footer")
        shell = ast_multi[0]
        footer = shell["children"][1]
        self.assertEqual(len(shell["children"]), 2)
        self.assertEqual(shell["children"][0]["tag"], "main")
        self.assertEqual(footer["tag"], "footer")

    def test_advanced_operators(self):
        # <*3 operator de-indents 3 levels
        ast_rep = parse_layers("div.shell>main>article>h1<*3footer")
        self.assertEqual(len(ast_rep), 2)
        self.assertEqual(ast_rep[0]["tag"], "div")
        self.assertEqual(ast_rep[1]["tag"], "footer")

        # <@1 operator de-indents directly to depth 1 (child of shell)
        ast_depth = parse_layers("div.shell>main>article>h1<@1footer")
        shell_depth = ast_depth[0]
        footer_depth = shell_depth["children"][1]
        self.assertEqual(len(shell_depth["children"]), 2)
        self.assertEqual(footer_depth["tag"], "footer")

    def test_single_semantic_id_enforcement(self):
        with self.assertRaises(ValueError) as ctx:
            parse_layers("div.card.featured")
        self.assertIn("Multiple dot selectors in", str(ctx.exception))

    def test_wdl_dom_tree(self):
        tree = WDLDomTree.from_input([
            "form.login",
            "> div.container",
            "> h2.title",
            "+ input.email",
            "<@1 a.forgot"
        ])
        self.assertEqual(len(tree), 5)
        self.assertEqual(
            tree.to_string(),
            "form.login > div.container > h2.title + input.email <@1 a.forgot"
        )
        self.assertEqual(tree.find_index_by_class("title"), 2)

    def test_data_resolver(self):
        res = resolve_str("Hello ${name}", {"name": "World"})
        self.assertEqual(res, "Hello World")
        self.assertEqual(resolve_path({"user": {"role": "Admin"}}, "user.role"), "Admin")

    def test_token_expander(self):
        expanded = expand_scoped_vars(
            "p-$_{pad} bg-$_{bg}",
            {"pad": "${spacing-card}", "bg": "#ffffff"},
            {}
        )
        self.assertEqual(expanded, "p-[var(--spacing-card)] bg-[#ffffff]")

    def test_registry_compiler(self):
        raw_registry = {
            "__tokens__": {
                "vars": {
                    "bg": "#ffffff",
                    "spacing-card": "1.5rem"
                }
            },
            "btn": {
                "base": "py-2 px-4 rounded-$_{radius}",
                "vars": {"radius": "0.375rem"}
            },
            "btn-primary": {
                "uses": ["btn"],
                "base": "bg-blue-500 text-white hover:bg-blue-600"
            }
        }
        norm = normalize_registry(raw_registry)
        theme_css = norm["themeCss"]
        btn_primary = norm["normalizedRegistry"]["btn-primary"]

        self.assertIn("--bg: #ffffff;", theme_css)
        self.assertIn("py-2 px-4 rounded-[0.375rem]", btn_primary["class"])
        self.assertIn("bg-blue-500", btn_primary["class"])

    def test_full_render_with_loops_and_hooks(self):
        registry = {
            "$version": "2.1",
            "card": {
                "rules": [
                    {"selector": ":scope", "css": {"display": "flex", "padding": "16px"}}
                ]
            }
        }
        components = [
            {
                "layers": "div.card > h1.title + div.list > p.item*items",
                "attr": {
                    ".title": {"text": "Header"},
                    ".item": {"text": "${val}"}
                }
            }
        ]
        data = {
            "items": [{"val": "one"}, {"val": "two"}]
        }

        opts = {
            "transformText": lambda txt, node: txt.upper() if "title" in node.get("classes", []) else txt
        }

        html = render(registry, components, data, opts)
        self.assertIn("<h1 class=\"title\" wdl-comp=\"title\">HEADER</h1>", html)
        self.assertIn("data-wdl-index=\"0\"", html)
        self.assertIn("data-wdl-index=\"1\"", html)
        self.assertIn("one", html)
        self.assertIn("two", html)


if __name__ == "__main__":
    unittest.main()
