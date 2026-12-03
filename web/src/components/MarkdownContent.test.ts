import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import MarkdownContent from "./MarkdownContent.vue";
import PageState from "./PageState.vue";
describe("safe shared UI states", () => {
  it("renders Markdown while preventing embedded HTML and executable URLs", () => {
    const wrapper = mount(MarkdownContent, {
      props: {
        content:
          "# Result\n\n<script>alert(1)</script>\n\n[x](javascript:alert(1))",
      },
    });
    expect(wrapper.find("h1").text()).toBe("Result");
    expect(wrapper.find("script").exists()).toBe(false);
    expect(wrapper.find('a[href^="javascript:"]').exists()).toBe(false);
  });
  it("shows loading, error retry and empty states", async () => {
    const wrapper = mount(PageState, {
      props: { loading: true },
      global: {
        stubs: {
          ElButton: {
            emits: ["click"],
            template: "<button @click=\"$emit('click')\"><slot /></button>",
          },
        },
      },
    });
    expect(wrapper.attributes("role")).toBe("status");
    await wrapper.setProps({ loading: false, error: "网络中断" });
    expect(wrapper.attributes("role")).toBe("alert");
    await wrapper.find("button").trigger("click");
    expect(wrapper.emitted("retry")).toHaveLength(1);
    await wrapper.setProps({ error: "", empty: true, emptyText: "暂无资料" });
    expect(wrapper.text()).toBe("暂无资料");
  });
});
