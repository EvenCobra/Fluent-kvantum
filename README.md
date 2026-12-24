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
