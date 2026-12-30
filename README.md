# OBJECT_001 // DIGITAL ROSE

A rose made entirely of code. `rose.py` builds a bloom, stem, and leaves in the terminal and draws them in ASCII, character by character, then holds the finished flower.

The look follows the cover frame of the Instagram reel by @formflux.dev: a magenta bloom, a green stem, and two leaves on a black field. This project is an original terminal renderer. It uses only the Python standard library.

![The rose building itself in the terminal](preview.gif)

## Run

Python 3.9 or newer. No packages to install.

```bash
python rose.py
```

On Windows, `py rose.py` works the same way. The animation uses ANSI escapes, including on the Windows console. When it finishes, the rose stays on screen until you press Enter. Ctrl+C closes it early and restores the terminal.

A larger window gives the petals more room. About 80×40 characters is a comfortable size.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `--speed SPEED` | `1.0` | Animation speed. `2` is twice as fast. |
| `--size SIZE` | `1.0` | Scale of the rose inside the canvas. |
| `--width WIDTH` | terminal width | Canvas width in characters. |
| `--height HEIGHT` | terminal height | Canvas height in characters. |
| `--no-color` | off | Plain ASCII, no ANSI colour. `NO_COLOR` does the same. |
| `--no-anim` | off | Print the finished rose and exit. |
| `--hold SECONDS` | wait for Enter | How long to keep the finished rose. `0` exits at once. |
| `--seed SEED` | `1` | Small variation in petal placement. |

```bash
python rose.py --speed 2 --size 1.1
python rose.py --no-color --no-anim
python rose.py --hold 3
```

If output is redirected, the script prints the finished rose once and exits.

## Preview

```
                             ##%%%#%#
                            %#*****+##          @@@@%%
                           %%****++++#%@%%###  @@####%@%
                          #*--+++++++*#****+##@%#*****#@
                        ###+++==++++=+++++++++=******++%
                #####   #++++===-++=-======+++-+***+##*%
               ##+++#####+++=-======++++==-===-+#+*####@
               ##++++++=+++-----=-=======-----***++***#%%
                ##+++=+==+=-===------==*-+=+++****+*****%@@@@@@
                 ##+=======-===-----+---+--=--++++=++*+*#####@@
                  #+=+++===-==----*---=--=*---+++=====++*###@@
                  #===+===-=-------+++--+---*=++=--+++*#*#%@@
                @%%+==--===-=-----=-------=++==*-++***#+%%%
                  %##====-------------------++*+***#*+*%%
                    %##++-+====-----------++++++++**+++%
                      ##++===========--++++++++++++*%@@@
                       #+====----=--++*=+++++**%%@@@@
                     %#%#####*****++++===#%%%@@@
                  %#%%####%####**+++=-**%#
                %#########*******+++=-=**
                 %%%%%%%#*****+++*++=-=
                        %###***+++++--=
                              ****++=-=       %%%######
                                    =-=   %%%%%##*****#####
                                    =-=  ############***++***
                                    =-=+%%###**************+***
                                    =--*#######********+++++++++
                                    =--+  %%%%%%%#######***+++=+++
                                    =--+                  *****++++
                                    +--+
                                    +=-=
                                     ===
OBJECT_001 // DIGITAL ROSE    876 glyphs
```

## How it is drawn

Petals, the stem, and the leaves are small 3D surfaces. The script lights them, projects them onto the character grid, and picks a glyph from ` .:-=+*#%@` by brightness. Colour, when the terminal supports it, paints petals magenta and the stem and leaves green. The animation reveals those characters in growth order: stem, leaves, then the bloom from the bud outward.

## License

MIT. See [LICENSE](LICENSE).
