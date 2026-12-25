# Fluent-kvantum

**Fluent Dark**


![screenshot](https://github.com/Luwx/Fluent-kvantum/blob/master/Screenshot_20181130_171007.png)


**Fluent Light**


![screenshot](https://github.com/Luwx/Fluent-kvantum/blob/master/Fluent-light.png)

## Nix / Home Manager

Add the flake as an input and include the overlay:

```nix
{
  inputs.fluent-kvantum.url = "github:Luwx/Fluent-kvantum";

  outputs = { nixpkgs, fluent-kvantum, ... }: {
    homeConfigurations.me = nixpkgs.lib.homeManagerConfiguration {
      # ...
      modules = [
        {
          nixpkgs.overlays = [ fluent-kvantum.overlays.default ];
          qt.kvantum = {
            enable = true;
            themes = [ pkgs.kvantum-theme-fluent ];
            settings.General.theme = "Fluent-Dark";
          };
        }
      ];
    };
  };
}
```

Available packages: `kvantum-theme-fluent` (both themes), `kvantum-theme-fluent-dark`, and `kvantum-theme-fluent-light`. You can also reference them directly as `fluent-kvantum.packages.${pkgs.system}.default`.

By default the themes use translucent surfaces and blur, matching the acrylic look of Fluent-gtk. For a solid, non-transparent theme, override the package with the `solid` tweak (matching `fluent-gtk-theme`'s `tweaks = [ "solid" ]` option):

```nix
qt.kvantum.themes = [
  (pkgs.kvantum-theme-fluent.override { tweaks = [ "solid" ]; })
];
```

The same override works on `kvantum-theme-fluent-dark` and `kvantum-theme-fluent-light`. The solid tweak disables window/menu translucency and blur in the Kvantum config and makes the theme surfaces in the SVGs fully opaque.
