import { useLayoutEffect } from "react";
import { gsap } from "gsap";

// Keep motion close to the control. A disabled action never suggests activity.
export function useInteractions() {
  useLayoutEffect(() => {
    const media = gsap.matchMedia();
    media.add("(prefers-reduced-motion: no-preference)", () => {
      const hover = (e: Event) => {
        if (!(e.target instanceof Element)) return;
        const control = e.target.closest(
          "button:enabled, summary, tr[tabindex], a[href]",
        );
        if (
          !control ||
          (e instanceof MouseEvent &&
            e.relatedTarget instanceof Node &&
            control.contains(e.relatedTarget))
        )
          return;
        const strokes = control.querySelectorAll(
          "svg.lucide:not(.lucide-loader-circle) > :is(path,circle,rect,line,polyline,polygon)",
        );
        if (!strokes.length) return;
        gsap.fromTo(
          strokes,
          { opacity: 0.48, y: 1.8 },
          {
            y: 0,
            opacity: 1,
            duration: 0.26,
            stagger: 0.018,
            ease: "back.out(1.9)",
            overwrite: "auto",
            clearProps: "opacity,transform",
          },
        );
      };
      const draw = (event: Event) => {
        if (!(event.target instanceof Element)) return;
        const target = event.target.closest("button:enabled,summary");
        if (!target) return;
        if (
          target.matches(
            ".sandbox button, .tabs button, .evidence-nav button, .facet, .optgrid button, .presets button",
          )
        ) {
          gsap.fromTo(
            target,
            { scale: 0.967 },
            {
              scale: 1,
              duration: 0.32,
              ease: "back.out(2.4)",
              clearProps: "transform",
              overwrite: "auto",
            },
          );
        }
      };
      document.addEventListener("pointerover", hover);
      document.addEventListener("focusin", hover);
      document.addEventListener("click", draw);
      return () => {
        document.removeEventListener("pointerover", hover);
        document.removeEventListener("focusin", hover);
        document.removeEventListener("click", draw);
      };
    });
    return () => media.revert();
  }, []);
}
