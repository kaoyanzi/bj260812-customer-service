from jinja2 import Template


def test_jinja2_template():
    text = "你好,{{name}},年龄:{{age}}"
    render_text = Template(text).render(name="小明",age=15)
    print(render_text)

if __name__=="__main__":
    test_jinja2_template()