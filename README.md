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

### KDE apps (Dolphin, etc.)

KDE applications such as Dolphin use KColorScheme for their widget palette, which can override Kvantum's colors. The packages also install matching `Fluent-Dark.colors` and `Fluent-Light.colors` schemes under `share/color-schemes`.

Select **Fluent Dark** or **Fluent Light** in KDE System Settings → Colors, or set it directly in `~/.config/kdeglobals`:

```ini
[UiSettings]
ColorScheme=Fluent-Dark
```

On a non-KDE desktop, make sure the scheme is discoverable via `XDG_DATA_DIRS` (or copy it to `~/.local/share/color-schemes/`) and restart the app. Home Manager's `qt.kvantum.themes` only links the Kvantum theme directories, so also add the package to `home.packages` or link the scheme explicitly:

```nix
home.packages = [ pkgs.kvantum-theme-fluent ];

# Alternative if you only use qt.kvantum.themes:
xdg.dataFile."color-schemes/Fluent-Dark.colors".source =
  "${pkgs.kvantum-theme-fluent}/share/color-schemes/Fluent-Dark.colors";
```

If you use `hyprqt6engine`, you can point `theme:color_scheme` at the scheme's full `.colors` path instead:

```ini
theme {
    style = kvantum-dark
    color_scheme = /path/to/Fluent-Dark.colors
}
```
