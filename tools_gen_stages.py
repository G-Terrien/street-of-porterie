"""Décors v2 : niveaux inspirés des photos (quais de l'Erdre, marché, rue des commerces).
2 couches par niveau (far/near), 16 couleurs par couche, index 0 = transparent sur near.
Les noms de fichiers restent ceux du moteur (cour/couloir/cantine).
"""
import base64
import io
import json
import os
import random
from PIL import Image, ImageDraw

OUT = os.environ.get("PORTERIE_GRAPHICS", "/workspace/porterie/graphics")
W = H = 256

def make(pal):
    im = Image.new("P", (W, H))
    im.putpalette([v for c in pal for v in c])
    return im, ImageDraw.Draw(im)

def save(im, name, transparent_ok):
    if not transparent_ok:
        px = im.load()
        assert not any(px[x, y] == 0 for y in range(H) for x in range(W)), f"{name}: index 0"
    assert len(im.getcolors()) <= 16, f"{name}: {len(im.getcolors())} couleurs"
    im.save(f"{OUT}/{name}.bmp")
    with open(f"{OUT}/{name}.json", "w") as f:
        json.dump({"type": "regular_bg", "height": H}, f, indent=4)

# ============================================================ sources IA
AI_STAGES = {
    "cour_far": (
        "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"
    ),
    "couloir_far": (
        "iVBORw0KGgoAAAANSUhEUgAAAQAAAAEABAMAAACuXLVVAAAAMFBMVEX/AP/j26+gz8rUvYuns5ix"
        "nXmvfVV5gFttZliQVj1bWVaKNCpdOy1HTkJEOjA2Ix4R4/YdAABGAklEQVR4nL29f3xdV3Xg+917"
        "H5lfsXSOlISWxNdbW1JoCbK3dOy0nQ5wLQuYtgMoNgY+/TF1SDD9MS399Wg7bWdC35vSlkLT4ZUW"
        "QxJTppTiRBHhdWYaZEcJtFNiH+nYAlpi6Wj7mlBILN0jO4REumef98e5V5YTh+mjnbc/+nHOufvs"
        "tfZaa6+99tpr7StME4hoIsJm1AQQIf+bSrP9fzMEWQIRhFCS/++C/G2KFCCofsMSgLJsfttXvsNS"
        "NvP21WUkFmZzHdG8QpV/odLpVdSMNj+Wm28E0f8GyFUpO/Cf9Tx41r2IoMzL5rPr/TNLk3Dj+vKm"
        "n40AgAjJm/xLMqJJJeBhLp790ZUQQDyHUP+80ia/CNlEiG+HwL9sKfNLxHxux/5/QOBKYC8V+byf"
        "dL1N/8uAF5fDfxbE50fA99l/Ftzm86iz7/2diX8SAuX5Lzy5718ePBQ3HXxeBOTQxKWbcWPC7xyB"
        "CosrPBu46gP36+dD4HtfZzeuxcISK98x6PI5rO+U/tD+m99+PgSKYtONK5e+Y/DNnIgrS//F+PL7"
        "zcOw/4mer739LmKWwgwQ/juE3+xM8Fcqf/c/ttzyyPMgoEZi1u+SV9siNWU+XV7oMd59Bwj8r9Ro"
        "uflmMwJL2+8JHwd6gkMU6XQppGGwCdDkO8LkeeCHG5cmugyB1j2vpUU53Dz7hBDdwJZDFClAAoNl"
        "Xs7+S+EgtbLFOQ1iNDCXdS48T1/SZXO6z4I/c7ws0W6scQgoZ6//F0DAFClL3/+ze4AHuqwoi+BA"
        "kQ6WOeVKBw01+bZ8/PiuhgbZLXAu6zm1/ex25fW5fz58GT8K4Tu255SrcLhvOQxibmoCfjGlmAS5"
        "/cBvJFuns/KsBhWa02/6av+A2jlnH/burE3/qYAuHuy560rPg1/94Ax5mefhn6rEuBAfIH0E0HcT"
        "z0zCNa99Gt4sp8sdL/1S2crc0vLSLZPbHuqR3SOfO3jmn4xAf/TqKyJQ/sG3IOiBfzxtTdiPUkGi"
        "CpvGSQz0Ayr+K9xdg/XPh8N/tV0MnBvN7bHlqxp+aeVsvtbzT4WPK6/8XHsHV6/2fKoc0Y9d99h6"
        "3+OBnbcXSckX2/Qtxu/YJs6sNdby7fizfufnRxuDJvNftV8Ntz+k3T8Nvtx+Vlyxru0FbFjKZTWn"
        "vq6KXqSyKozBMU96EAq+KGv0G2vQkGUPLkxPLxybZlF3v6ah6/9EAvT49L/uv8JzFdVCxM7y91ey"
        "brY2emRHEdnq85d/EJQ0+m90kO+a/v63dt+/TYg9cytNmxYz2bLb3tduyJzd9m1p4fYr27rCc5Mu"
        "54j0UWfl9ib9CBEF6Ta12BGCAPoYOZi5xaUd9/ilM4S1z7zpc8UN+Suf2vfwmDk+NrM9BeB1X7rw"
        "bVdPYaLswnNWgk1CvTR0A69Yu9ivRrYMz68/trYl0FvnmSdn2dk01oTpsHGFHG2G4qqVC9nq+WMN"
        "X2ZPuOsW1nMxU4ZREwh9fgVDJsrL9ixQAqx2poTKNjEQC92jIw4UIn70qbvFI2r9hU+rIKzoPxA2"
        "FP6dlMdoCMSKzm1qGlaW9TQ6Zxg568Xc9saOPTMAF9zW75p5DgLNygKJyHsA2itMQ4RpU0H01Rq1"
        "xz51cV0u3TxpstHUrvUESZzEeShDbnYxUbmKQtSSYZflmTn7mvvsw2Ue2plRpyVG9jZFCYLyZc9Z"
        "YFREKPMIQkqgL44yQwQbBkBxauUJdcJkpmGFM5aJ1Zvvf2NACos2HU6L+eGLR2NiYq8fO20GxEBZ"
        "PNjMGrWGby75xvaztVnP6s4UkHG47fCVuS8A8n7ge95Ggk0hHZ5vrfasFmpxF7LHhObgx/q3XPeY"
        "uPbT19x38e4gpkhRBagCp9PCplboh3f5+uevb9wmp8fSHZ9vydGwN3SC0HXrFMpya/LoJZhhDoiw"
        "zCMQla4aWAQgLg7Hd++YX5sv1La+ZjjQv2+q9th1j011zamvdz0uiq51RaCdshATgyrCc3qeXEhO"
        "XvWQe3H2qsnu482VMHRhwz+5l6z+cG3bZ2wCS1mpsIUCigsZQLmKxiHKCOhZBF65sJoU87JfxYVF"
        "FXFiTzXvPfXEua+rxQE3MWXznnxr3pMHLonznlOWcjWWMbZUW5Xr9fSvFhf8TLPb+VXfv+TPbVtY"
        "X/UzK92rfwF0T4rgL9r99/deMvJ2c2K1XA2RNkUF/SkqLvqKAvtglBbzxZPRyvbMOGt2lvaUTvsf"
        "+5H7a40gNSzaokjtok0LVcQo4hMUXeMAnsb1D3v6+1cFZVO7WuqVBZbCi51Blu9vdGxH7eSNd9yw"
        "PhddGE2Bw/LUNrUYJzYtXDe5Pj0WNiMzIvofE9dOXXP22rktd4tlEdCdMl8tngt9jrTQzgrtUgsg"
        "0YwBDG5IclrMDytgueG1s+nAor0XVdgv3ajS4kvr66uEcVabAfvI/PDO2VFZKFQu0CEjt/KZl31z"
        "qWtOfV0tDhWCAiCwWKSnTytiztl5zpFjGwcreJUDZ5PNpGxe5qpzJ1kij5OClESlw57A2kduWiSC"
        "ItGK2AbDW4q4uLbYm9hTd4arj6tcsTXfWQ6nPflw2pN3BUmc96zYdKsDsFgoBWf87wGiH0CESE3c"
        "BJDau17VI8pc9fY1IylM1AyVbnhSqxTE+n3cJN68Gsckqp5CcvGYKqMkTnbOFU9GOc6mE1M7XAji"
        "5vv3bqk3ewPyRbvYs7RjbkdqT++YL0Zn47yvF4Ay6wzuZX+0gh/l/dZtUyK8uNLwNrOZKkaXdty/"
        "rgpOF/pLSUI6MrqwmgBJMd8WAUuhZoXUYfPgx25WI197w8s1DD35mvu4BwINFznl8ZB74BQJ+lmW"
        "fYnrsGKpPy+dLpsBkJNTkvvcrs+n1hduHWK64r+eL3Rjh8ptMiotVhETFzEH4JtvfnLsyaseZLnN"
        "TiDYzSijYlErYvrAziO9Exog2lheZhuYoHsbWo2j6F+SuleKRYChAVsUCsA39Foal6KPuIixQapS"
        "VaiiSOJKrJVtq2apqy4FFYho1bSFbsg3PDzyRY24NQV/vOr7tT4sWSozIRlphiZMQYezfa5fRyZU"
        "Wy8aP2+1ggXN3bGdL9T5KH9kvpgvBhbjJE6sLFSMqeTZu45UlznBJmq3u9sDRS+8/DXzB1xtUbZm"
        "QPTFFoo/QG7P7HxhMg1LXrPsl7zM7FLt/nVLkmDTEcfyfDFfxJl122wSJz2UslRqBPs//8Y2N8Op"
        "SpBtvjNtvNTow+SRQotYfQNQh5px3rPyq9/4MzeQdySCam3twLMjSQFSRJinKo3nCiVtk5jYCnYN"
        "B4UqipmHu9u9ZmNkexeYbJP1WGEjei40NEDekxftVW7377196tWEvt+EqoyaoepRZSQjI8qoKU0o"
        "DZyZL2wqJz4Wg1VFXNjUzq/NL5/bpo6pxTgZda1kszx1+nA0+ej0dHbpqTRGU8t5dsmZC8nBeZeR"
        "+aUVlxUZmcvyDMdZH4ndb2cApXbkRZoUSZEk6bEk1c660PVQKA9ZlmUY0xY3Y8w4BBtYSQ+IUGq6"
        "fmDqOfBpr7rdQA5N8sq736RkiRXvS5qZnuJe0vCY20ZqKVRukzgJZSnLARETF6MZ8GbRRGTaSR0D"
        "GH1pdSwAyibLyB9KX3IlDABKGZ7jOb6t3OMq1b4+/NeWPripiIs4JiZmV7tScQ+DOrDQ2s5Hx/UL"
        "3gNP3y6CalgmcMk941evDBtA9EvbjEzYvyEDooxkqHpUAVYlYi6+4stVMfq73rEa/sPUKuLgJ1fO"
        "X/ONQx8JTJ8GsjK3aaWaipT724iETm+4aUpyCGGpdq4wmW54VWhnMlWowmSji9Y9YgtSlJ3pvHE5"
        "JutDiyAO/sX5B0emciiPvDCnyWERHBD9UEbrf5TyKwQhPH5hk3Ms725fqF9178o3UaL65ygpgZy8"
        "3N+Ii4IiWH27A7xjwV1Gv+gYlFOhAmwK4dPheQhXg6h1dP/UhOgdTlHRg+I1suvAX7bfkfn2DWYU"
        "0/WH3lRd6gxANzbargA5k9mUAs5PA4iybZ+1i68sc18AadU5QBDkJSDKPAXKIvjsC3ZE5UCD53i5"
        "snoF59YVGZlIX+N3w24yjKvJzET6Gi8j/Y4TacqUn9uAuokIF78CbekN8w0KE4TngVL0UY0DaS93"
        "zj0LDcqFFDIym3anQJxEPatEzWi1B1jdurRyeE/pWg9rAKc3v5n+wCSAurw5EaCAyjwqgThcgcVL"
        "NXIuL7JvV08ObTv6ckkTPas/FeZH9dI1tQypK/jeAYMeFn8IgOV2k/kLtj64uhzlz94viDb6nF/u"
        "z2tj4j/SdZ27rA85iLBZvcsNLSXrDzLq8JmsNWgLiHAanwP4nmOdddpSTuhEAPGmYW/LVd+RnLn+"
        "0OnuuZdVd6OqH4Ck6+mZcKN+HlLm9GlmQxgIm0tff2GYIwdvcwA2xQyOQJn3t9pYS7F38IGJI4iD"
        "n7y6Hqx9Og8Q/eWeTnu7QnqaZSXh51f8IieqLpSJNUu1dG4Nmv/qso3NJsByocomlE330tEvP1HS"
        "tb+3R/D1O3ryxu+m+5qRv/13fucSJUM9BeVU+z7Iy8mJB2/eTFRRkW37SggwDVCcjBNgcQl45WHa"
        "rF/MO69E4XZBkvTp8z/8tScERdRc/8Nb7j346bABzfP3vYpko/VL1GsjEJ7f5CIv8x4Zdvrnk0v1"
        "86NAuARtld27KMILOu2g3L/aRIS53pBl1FbyqSstofPL7poiyNWza2xojyaXrJdL87WA776dCMpj"
        "N30qB/iB4aAO5bFiSlPmbZT187jLQ+59g9uEmQyretVgvFSMydwVGwDoj5hePb+6a291G43baZqM"
        "71lOO1oObrrsDQXkILTP8VWV9hiTm2hyuW9PX7kHAEuQ3DfZAUVOmZVH8xx8ZyMeFPnEpTcKqgiB"
        "dH9v3uNyIBfb82buuoJLEt0mQAXXN65gFW3gBmH/VzZu25iGa2rHpT70lFQy4OdaG7Ob02+pOeRY"
        "D2773/8MoFsBYlzsqSzFcDkIobhYYfD88IHLyNWumb+4OF2/1Bu543QlTcfwHTN2oZUtQHB+moUW"
        "IMVPHAmO9udQ5iWUHwmKEJq4IcK8v/w2GOSXycslZPyxifZV65vde6diAPkrn3/THbqil89e25NH"
        "PJHhswOAOp4FWQSI7hTInnoV0J0KyCnd88MXYfNZcQdVnzeRRaWvfurP/qiSyXJ5w5DXnwUDgy3H"
        "0eqJrMQ2BWBrp1r1b8wY09/uY28URf2bYOrnR68qOymfmqBjLKj2ROwA/OZpOqC4pKU6lw4yhBjd"
        "DcWdZQ5Eo4C9czNbnheFigxhmBNuOIEnvszmaX7T9fPvnl978EJdUFx85ggEb2Eclg9948ilz90N"
        "z/sqUPFFddRCuukDZzoz07dHAMjJu8NnoAo0yrufby8QNhOkI58hiNHheb7tTpN8/t3zECgvgWxu"
        "mkdKxGUseI7juomMIKdUYepWWw+uJZs+9JsJUFHgn74XVBVBj9/MgqgJS1vqV22AeGQSUL/t8Bef"
        "3Au8XrNpGtoM3wcA82rzpjFcad/1soHfFLt7XxmUeTUflk2xT+y/urmxQ+BTqfHn7snx71s34P1n"
        "O22aTOrLNkEDgOL/IwmWaF1o4s91XksLc1rnfZfWE/kI0JcB/nt/uvUx29qwMkcNCAcwDogzLths"
        "VnZWRp2ObO52uImGX//VeEn0rG5te0v/7pHXTAM9l3bby0uz96NPiK9vOLYHq039MY6baq0rTRBd"
        "rAMZTYhEDJyJNmRq04xUZphLy7Q8jyDsWERlISIQCxsItlHOAQQrr72z88jo73qX4Ot3lMcH9Qtv"
        "h6dvV8EhDJQRvwfvzqWG/ps+2eG43L7aWZr5+35p5o2XGt8s1cCxzYTqlAqfsik2WMXZ2/9iYU4s"
        "HvowWw59bOX8Nd84dKeMOOrfh9gK5GHpVlweMlBVl/nmBp9tOV255Fd45m/ofFQeISzgsGDtU1DA"
        "Ud/RA1Xz1Qr8ii2HV3x6pXL5+1EUivLt1bXWB8mBgyAmADBSNi9Bbr/b3Lwy+g7K5YZVs5mL5jkL"
        "YBwpIXAEyspaSZDRc7C+UtxRZbk9v9p8bomiqh0ZjeqoZwBAQ0pOpaQnADjkn93m8rMbaq+oLo5i"
        "Wcn/14BDGQLNZtY2aruXZrPmqnw74MASAhPVwiQkPEpwuWYMvdxQJ8lAmOk8uR6gxCyxsrVjBwor"
        "wRUdfKq+VszMfU5v2IyaiNA7ERYrK7Crmdv7cYb0pT0zsTsC5C8UU1tuHDoRwG3itg0ESgEw0AAW"
        "WvYoCSsLgJ8eS4AFaSoNIyUijFoz7bcGwjJv64EQJF2HRAjevfg/iVtnr605hng00hqw/3h2IF65"
        "+W7ELZ8IKdI+AijpLCYoV7tXaS/Pi0qxzQL42VWdEzndAKIyxxDDF6L2ojgPuw5wYkGENPMQj4go"
        "RVOYb0TqmtdFeUiTZxp7HdmgewE60ndDeR/NiRc+8zECwjt/+Z5fgc6WnwQx0CgB/webWLO4GNEE"
        "D+cOrX/Am6N/N9U1EU2jHQd45vfko5xwXROUsP6vuib+5MHy9QzP+KYqy7LZ7SKg65LDq9roE/kL"
        "nzlwZwC6M7VH4SqhbIbNR85vi0ontJ0U4ev0V6a6fsm/TxziK1NKy6Si1sRvcKUSkq8AyTS9fMh1"
        "TcDq4dU3y95SEO3/+XYlp9MqjPiFz/xREABCEZZQ/h6Dtd8oD+EWnDq4/gFxgDAXB2cMLWSYT030"
        "09zmqQZ61xXhA9EME/hKuDWyfNHvy5Vykv2UPznmyLtCookpQQko8t48yNaTOf3f/zCoHVj7cflJ"
        "V7jTttu4jC680/WpHLoona5PZQR4sTHjWXdlBL77MxLSyuljsWc/wwAt3wX3cKBv/XDXy/hpvyen"
        "Maaaz3xXuP9umcwdvlOL5ETuAl2bwnK0tr/BAmhm6Kc81blqIXUptGjz6/kcoo+iwDGBR4Jeu0Na"
        "ptCsE8AUOk0eOD7wKEXyN7tedfS+X/uKlENj2+7vqtceS6V1J2pvlgVdVpdT3MwKAcQwwQoBpcNu"
        "sm6rHZjnFJFTeQlIUSi+gaJAWlL6K6LMoooZaUkZSJLpaTnD213KWCP7EfbJRYKav9/50SIjYB2p"
        "yyMhkhZSM0M76qpS9leeHcsUW3XeoZEcZIJZFIXDskIXOA6so6r+eKR8gi36UT/AGm5Lzd/fsByt"
        "7T9dgTzCzdxr6QrLKSZYoSvcPGldsRTIqvOVCLywQmUCTxfMVKyYuJ0JWnTBFN8jveO3X3l/1xtr"
        "f55Ky2ztzRSyy+q5igdbwmcEhORIWtXFRrkiD+68TAT6P8BAh/t11itW3PC066oeFHC7ZIag7wxv"
        "bnz2RvaxQKD9lLO6zAhoQVh+EG7miYoMlzmzuq6AgThSAWqLwDMz0jJFPwUyJGWAwmHvQrOODJml"
        "a13yODIsXVC7DhSt+xuW2Vr/V30LWYE8VifAV70XbR85kF9xdeghJK2ooJH3MLAheZUYeLp+uC2C"
        "FI4DUxWUcka+3R2ZemyCWb+PR6WyujnFQTK28DTIkIojXWFlx6sNEsjqTlqlqdqvYBdg2TGFZbZ6"
        "1BaDKYY+ygCFkxaP/BGCW/4wY0v4ODfoRVt7empBF9pNTew4/7mXVmzX7j2voT7l2hy5JAPhCxga"
        "B8MB1p58cmjoK8GTQ0NfefKpA6zwev102rDzf0cXhWOC9Qq2Zh35Gz+GZQUFU3zPVCEDWlAvp+Rv"
        "13I5QOv+xyyz2UCjWKOrUgeuTewriH6zSZ7DUrOgbQ802zOONOND+3IGKmFMK9iWFHW0Gg8TrMOP"
        "4aXU5RSGjC0DS1OP1ZmsvVkumq5bxwG7qcNXLmFb9uDZply+DCEFEjUxUemwAQrHxFSHIildKVOS"
        "m8noCtedrPegb4tHZTAaP8f8C58LO6/+lIAugfT5g7scKAVDyiNv7HCjzRtZ8bbODP1YqiSTZy9V"
        "K2glQF8ZZTkhRKFHxLGJrcvO9sUQR0UmxIh61lvtUjU5igJd6ebZSj0Ed/2Szqcm+jsv5Fsug/tS"
        "iED0jV48+raf3iOePvzyM6O/BrVperd/7uTb9tKM1n9zVv2uhfGVB48ePvHbbznxbwbwWREGCOPA"
        "U6Kfo7il5YSJWUcGy9bO2PbjtphVhiEijJ8c5yO/omLYfed0+qZLEqEs7nFCIItX+pcu0IyaEYSe"
        "HOFFuCjy0fyo+sO7u3jmybMOKC5h4Cx4UolNYSAQQKrbkCs6R4osIerV4cu704vp/jxE2ZOiV4Rf"
        "AHLCfLEAR1695zZC6/KqE81SLbOEKNKzLy3Xdo3Dgaayj2jPbMVHOwm0VwSX+YhE5G87/Snx60uf"
        "vr7qbB7SS5giR7T91mJbMj/4cywvA6ozG4QXLjURVhy/Yexl/7EMKUvvV1ciDDR/9MfeUwRGSiAF"
        "nW4seaoShaH7kVvj3W892MzTxTY6ot+jVV651YrkpH8Q4NofsuKyDKA2Z2SHinBhbOSlB8npF1pA"
        "ttQECLsjOb5n4VdeNbd/TE4ha10AgU9XB67Zc/ilP1o8/MnUAiOnZiuR3OQ1JIeT8NWvfP+bpOu5"
        "+Zmfu1ymNmFTJRJdrWHXx3pwL9eapNJR+YUD8n840YVx3/1f30XXTeevOwEEfcnQgaakoFRlkcj+"
        "UJ8q9BJtiews3dzLADnx0C1e5KHI9+abHQS9I8Bm72PPlrMRXdtzwKqmdjBdilDCLXc018JT9Z97"
        "oPm66x7bcfrAJyG4NngzQJGWQwLdCNc7rfijZTPn+zZaVf+ZKGY51zR5x0eADeH1D76+rQXTiiCr"
        "BzRQn6JsQkQfy6W85uYC/9IDSSH6GZZX77J/ckHXnXqT7G79QdmkMi9kb/8G0SFbajPXAvB9vZHP"
        "MnDH72vO1DczIA/LZnOTs1AIwiJJRwQgs2bedCHKLoJaT2DUmFu/davlHdmZU/yxCPLr9WZOlsjn"
        "aMI2Hj0iSW0TqbWsfyROuGQTCf+swBCQcbl2AYGP6DlfXhCsz+tEVakVMQsBeWhPf/z9R/ZvDMMU"
        "nW9Q+3LwIYDQArkP7wT4Rn1yZK7NApmXzWko2zv9ZXs3MyLoCEV+tYchRQykBQotI0Juyk997laC"
        "0D7crucuhY63RU92d3DSawA+oyKPf6iXSIZFAklLO92E9nabEIKeHBG1U1RymYdVf4yIm3jWlKV3"
        "NQGl6/+tDgHBhgr2p0ae1fve3voMAEvrYnGz4I9L//qa9DjY8n1vffSGigXm0TOAO1B50WxJ89rw"
        "Qmc8OZ1g1MDfm7aIlYuUQDDB/0F/CVcy8foLWXEHr962VUFivCOmmLckdrVb5DaNv/Hn77rvhW8a"
        "/uLwvE2hRAxYmviGT28t+0N6VssQKNToCmTapVuMbrtEy49DEcCdBYCd2wzaLDtgEQ7fUNeN/pC5"
        "rXOr9SMTVU8fFMA3Pvn0L/7hz1L+IU/gmaE8/8zJYdRPLjyS/OS9g6/qFZD+yun8nqtXwghUMWsM"
        "IC0ZRhR5CALKPJipVzKv0ECZ9yDAL2QSIjU68oovq7APqJV32WKbQzuKeUpSmPBdt1z91W9sWdsC"
        "HmY4pQNU+sqZ0eM117NTNENym77Zlc05XSLpTsF4ZO1cuHrJLReAreLA2mbVN7JMvmjN/ZCbSONX"
        "Bq27vnwwV6FvbJuzyEyFTvqZvvDJYnv2Fz+85X3vXgFx7ZFwCxDmElhP/+0oi2pASIBGKM7Fxbw2"
        "ryUjhdEV0pscuLZzjqaToFKoxKY4fPhPfv7s9/0CP/1fXhnF6fDP3vmRpPRHyubaXdW4cOApz8fD"
        "cxm39ND8ygW2/OTBx2++mboYERZgq/ToFHLEKoLW48WdiYzi2ADMOmlBduStJEMinUXFUP7Pn1lL"
        "UL/+4Q8OM3f70bH8FWtpoQ7sGK6v/eFTa6tCy8hozUBaF35ppMkzT5fvPtKN+FR+y91HpOiTsbja"
        "gsmN7toX7pyhJy/IZ10iS7HimiED8SjMpiA68u6JrcRfb2lNL6eBOvQDHz546Knbi1vnn3nB+yxv"
        "StA64yLfXF8NoU/PhYspJWJvmZdXU04dZktIT/4RvWXNl/mxtMyL/V3bJ4XPhDw/QSvELkHudZmX"
        "d3tCRDwaW0mRL55tC0Ezl0Baiqt/XXEopul/6wPf+NYiE//pj3jmpfOxkwycDQVH3nKX1f5EzhKC"
        "B2fmr54peMHbDt3xi47HRdlcK5lp0ZppoZZqLC2mSvwNPBmqItAS3E56bs7lScBbK2LTrYpkNq+0"
        "g6RIb3rn730o/olW+rW/i/6jDMsLQr+QL9B77sCExLTS8O53leHjOAfaE0KLnCZ/QEQ5xddKITpb"
        "p8wjsWALX6d8CIqW7JcMOrku3LZ8ZnomJQWR2zweXXwkYa7PynrXWwficPpYHBz5wCvd2W/88rUv"
        "1AcWV/9t/s1U9L5simydF29ZyzmHjtvzbbBMCFs/cfeP3TGBDru66IIABUUkQHfBSMj5iYLTJ6ZK"
        "b576sfvyF/9+t29NrX38dyAPz7Xu+++/GMfgk1Ta/jBsTXPv38Zrjrt7Qskdt78Y3vwL4Q+G4uwO"
        "ipT6x/g0dyFB7hvOqYchIwG37Fu/Fg1vuSV690Hq4Z56KOLz9JrxmuwVlJ+nKNeP+KNT2eRr/vHP"
        "l/senoLWj/096z+39if+xnvX0oujxDEBC6v11Mt9MLx4+uCv/e4v3PFDv/gMSyNv4urVUgGkVzXD"
        "5sEjds6MP+Cic3xsOI3vBE6OZ9en3APYlEStpRAuDM6qZdkvQOwh91BA8mSv547d7AsnJn98ghNj"
        "9xS/8IaPdOUvSnFaBjJ39VWpupt29Atf+pOXfo0X969+8psTTCBCASjrLLf8sTh0b85hYPu2ThTV"
        "LoiRl+KpYqAxGHMvOC9tyGMSa1Pg4etv4LqpO2Ze/ekPvvvGj+//VBoj7dL/88QPTr1LBKA/19eK"
        "ixl56uVdf9/78Vfk+u5nROU+1svuan/OFj3B9Q9VE4jc8Ud79KZVevcX/uS/bJpC/MBAiXZQPvKI"
        "Wu5j5wHSiXu2k/V1TR342a6X/OjfimTfi2wCMc/M3DAfeRsQ5pwfP5mTat+SzRfl3+IZSpwFentl"
        "4SjU1iqJQWr8BY3btPet7lDeVeGoAJrSaaSuDFTpD6N2u95//1+c7Trh4ePlbTvf9mt/OgEOTuEL"
        "Tu+Qx4Pxq0hz9hbdBPLFB5mCg5gSKFdmswSUjiuvpM8yly1etg//XQ/vy7ms+Mz5LHOjxhgxYJuP"
        "n7iz/L/ePpoe3A9vFINyPRQXb49JGS7Vf1IHxXzA+RRBmNMvz8kwh5uf/tgNh6IsXZsT2DQGHY7m"
        "nd1WueOhSzvNUkdPvXqHii8FSLA4Jr2sucrLb96rRR/2mPqPkTol67J71Pan9uUvZmKq68ZT0b+5"
        "k7XhuQCW7Xxr18lTw6dg4si1Iizffcofjh9Ru4D9Mn/mo7e129cOn26KBfAfOuUDnnpL/t7OE0fh"
        "8U5q76Qv/+HBfnNzmsRQvuKdcXbD+XinUOrngOSmonnD45I//gkb1OfLpVae5pQf/aP02neKdxeu"
        "SIlljET7xsvKl3Y9AVTTZWo3W8y/m8e+cfoVzeLXX18HIF7WsmIDeE7M2QvFvXkMUMTLh1XxTjcR"
        "r/GIBU6XP/zjryu2HJkIoN/hlyGdgIdqR0NiFSPtqW2ODPFNffYgpSsqm3bUm+OiHQPN9z70p8W/"
        "Orzrb+3ZhYcrBBK9yZFUpML+46NDcZEqi4qTvlJ8WP13s/XFqhqxkyje+qX7g9PFQhDmqiVG5tO0"
        "eGIvSO1qLvUOkNvF7besPV2ktoLqyVRZpJVM/kHtU8nkF56JUzdyoUhRloK4QyDNIl1aPPAXaS0t"
        "kkqYCsq5ZneXGr0Guk/VYEs6oANY2fKvZ0JLUsxbkCPlbHYp6obmj5bh77wL7VjvmsVCIQaU9ID8"
        "gn+0+UskbnXi2pepGEBxb2f/y3F4/j8ffefZWaluTZOKgypmV2KT9OT/rW76x1HkT3xwfn5fYGcl"
        "wTjFEaxF6Z4EkPj+RQBRRGvfyntmrAPlLcbL46WrBuJa70uKq7udYe+//8LLZupQRelL7WoOIFZH"
        "OdyT2jJW9khMCkWirCVW5c8o+m67Lph+BV9aD2CcIk2UxYjFchFQerG9ZTYQkjAdhRoA4122yXtW"
        "6hfNSTPIoeTi2evy1CbVlrrPcCaTniSet3beqqhEDRcpcQKtBBuDYO2vv7L3wB31bUNHA09aQCy1"
        "6EnxSO3dYmd5EpKo4jZXFEq7KqSwkAMdMdPq9W/6xEsuUKh+ZK8l1qCrffcMj4yTp9LYsh1hPI9A"
        "AjEJJPM2LtIRPnvnriP/CYKUAojzrSkSVVBeINqeVuHTTUZncZXruSpDTPcboBS8qOx/76+vhkRX"
        "l7n+GwMYugvRSSX3qK0WjIuamZSV8kpQw9i56UjFFGlYvMLtmgiQoKNmBrJ/sUhvFpqes22IEcRl"
        "3lH+siZ5cHjgATkxpfGu1bpz/vD3TMBf88hdD657kB75WcalAbwrlFJGLA4Q4WlHlJdFahERxXSk"
        "4mJ++E9v2icNwoZJBqa2BPskaDFVRcdIKJsrfnI2NcaY7oXzH50uAD/1xiyTeBT9QFOMSCMGAA0D"
        "mTt8+KPN8005YIskzRZlWT0/CGlsBTAHiqgsknlUvHY0iFw5C7LmMpT0odueN80tzqIdnmZFCst5"
        "UhwDZ8ikbmhpUGbta5rRO18tqsC64QKbGjVc2Kla11G6rmv8W1hrM07q7i3tkTgM5CGMfOkVp5Sy"
        "aRnM4VHb25ONPaubF6IEDBnQFJXx7KfJkD7r0hLQmc0ws1c9qUlbd9gR5nxWTnKhOAtnyGhMFKhC"
        "p3RGJj4bNbfeCVCkdpdIESWctfNr8zYNVkbPbvcZILVwqtZcfXwZ8OcAGVGutsVaOwxeZnStQyo1"
        "o2svAuSZgyVCDj28L1VFfw6i2zHr5BvnptoR2hH0OlacJm4fppDaz4WFnkdBkdqgdFWKi/aZFMhy"
        "JUDqNkLNptDagZKMSrXukFDsS9W6z+Q291R3UVCklrnihPcZOohxZkGPTum538gaOuYimvfdRmSy"
        "kHP2WBgnB49QljM672LnOVCQBqy4gykmy9rnUkntfIYbKMtmgn+BDjVpobM0o0rP2TGJrAFKv6hQ"
        "Cgmxn++VKbCwYNRVyPSJv4Sg3sAqkPoBidqjTPaWlCQ/AkL0uPqXnFq52aZAQGlT0yaCA1mrLleK"
        "WQcHTpE77PWToTOAKwQYsBLvfvi/bStOOIn40NnFDx6TBgzeTpr1u0JXdz6TMOwwe/NiUhb1z9/M"
        "7bcT5iEx6dY5MRfEo+tJam0AF19VDbqao5MT4Zc+i8Rwb+3sdoc536vJmvSxf6p2bh1UJmv+txqZ"
        "6ukqYOns428952qNmqNL6hPZhVA7k0lOvV1hPpxD37Yka/6F3BkXaQgnH8Ld8WVuTWdfoWyeivWH"
        "2KoqsZfCdiLJ+j+CUWdg35RWNlHrrusHZ8YyJz1SYyeRtY+ko689/on3ypvqD5x9f316V98+L+1n"
        "/nHJIT2y5pA1Z7yTPU2kl9ScdsgRNQwpeahsjNq2eCcEKYvKViF2go5/zLSGikwa/FRtNlxPebt0"
        "jx1Yb2hnWMwA1n9aveO9zQemOXvTqtB9Mdmcldf9h2ODHvASBzXnK3Uua85LJBh/NChsnFJXKaid"
        "qxYQHya2FxcBBnpOPjZRpCD1+RQyw46pyroz2EkwvlFz0kuNb/zjwy+beu+Muy2Rbxn50Gyjf7T1"
        "0iJfcOgZLWsO7bJBrxu1mTHvGJ3VzniZyVrDayffHCbFTWqfKAU9f5oS3FS0o/Rjf49vuO0Gzk+T"
        "YfZNgvGZNJDhDJl3UhqnXSa1/zP9/l/9cuweUL0w62Rx562Pp8kguLFMZ/6ryHHvnHFjfmbv3rVJ"
        "aXBujMyNefynZP/Wta9YyUjub5oTQUHDpkgdZgVSnyh7jql1J/dNZs6QoY3zSxetq3mHNGrtbCWs"
        "Qz77Dzc8fZRGP7AbJ+3UwXrZm0HLYTAu0w7pfcZYcViO+cyZMT+jx/zMGJl3w8oCoIxAonTKgC3v"
        "Saa8w37qmD8jjU51pUYlE27A4p00JssSgcFLsjUrH3raGXTJSJn+lAGdX3QeI7+q5YJzxngcTmqZ"
        "uV6dOa1rWaMufcNkmTSaMgVyirMWaYqM2N8zE3vfmPBTxjck+EyazLt9JsumjM8yo7NzHrPjMZ0h"
        "0aYI/PUPyhhIDr3zVj48wkr6YunwLY0frOG9k9rjpdZ0Z7qSbamd9wbtl6xIQBBSYmWWwtFjFEe7"
        "TG2qq5Y1BnSWWTK00fe6fcZnDbMvkxRSZ7LYrRse5yxj0u38aJRGGvXI773z+OrAh7i+oeWgRy44"
        "WaXUorLMGZAG76TOMoPOZOYExGhd5hKbBlha2ZBNJEi97tBnQMxI7RvaDWSTAH5Ku6H1zBj8vW90"
        "KC2JF82F4yYbnwYeYeDq102kF4K6q2VSarJaJrXcM5dnYHNpFhpjxtUy7ZB4pEahdEjz8Dvt1xEn"
        "qzTcIXvCDdkTjYF195ZPBbd+Y2poPQ3N2EdBDCwYdeOUwTuTGTU8Kd94/+N3jxcX+sNMSwqF2H34"
        "g/N7Xhte0LgaDlmTLDT2hjYtvnxH6+eR2jvjnZYZUpNhorjrjeGFnnvZ9V2/IE6CD2cbNYmdlPtP"
        "OAPjrRnIDN5t+Xf3lrumoyYG9ahg6MYpjCv8ZGYG7zi4o9Hf85YE1PD8//zp3pf8QCbRbfXnpc5g"
        "IAzN8Z4Vp512oB3GNzQZxCq2yp5RiTPbAqT3UxO7T2RmFp1IiXcPSPDgpeHC7qu+eJtbaDjPACwW"
        "oNaSmeCWH7zxji3vmOINidMUamStP1824YoD53TD+Jl6Jj1LXj5Ym5USGiajYciMXmgYanN7z1Oe"
        "mXWmduIvxUnpF2QmB4YnMd51vWG2UXNSZ1JnoKV3UoNl1iF1hhxYP3msMfjL33NV/9dv2X1L2DE5"
        "PvlWt3bf8e6Gd9p4ByarJhfvjPbO4GfGMunRDu2qZZVn0Oehx4mVTG5fTrEpMScaOjOqcBOTUgPe"
        "VQm6ruYMZFLDV9Lj8vX/Jy996v1FkO4U1xzMoXdFfGHiDerQR151uuUAk8laQ2dI3+E+Umcmo8MC"
        "U/3KmkNacVJuPwZ2EuPd0PBso1ZBzdBuqMik9s6odaeX1ETqFz5dyxrBl0U0/0vx1r+tU2tMpLCr"
        "3Pq7p9UZ/bW3F6uLtBqVRaUdJjNVRmSFhK9Sz02lIyrieilWmIY4QQ1PGiq7LTNqOFXrDW3nh1NV"
        "7Lh/oLBpobITxxls8cr39P/5XT+VFJ/Zxs9ONAHR/d67QOpsaK/6kalidoMFbszPGL0gjW/oymuB"
        "rEm8bCMi8Q4xHlFWS35ZLEndjPScCFcuaPKeJakplQc9u9pfuv6Fxpifqf34L/35J952pKEzw5a/"
        "AuCZV3oMTl3XdehV7++eNJnr7ydD1rJAe6edwbtqjtwgjqxJqqfBao8zWSbrWUODz1z9o3Isg2mp"
        "T0o9zaAHf1yz0NDHxwZbD8OFr3/iJz4ia5lU1t9Xj6C8oD2Z8X7L2pEfhN7MmIwMalJ6nKxMXC+9"
        "bBgypx0OatI7DL6hxX5z3LSRwWRSAxkDpZdestAwNSd15kzNmYVG/eF696R5wZ3zv/UjU2h5bkJc"
        "o/dAyfsfuW1ppoBdrb5VRk8cN2RInWEWpMl84KsbMulBarE1ven6ycq4AvF9x+se452s/tYc2rXV"
        "icbVnOyMSsNCQ+usUfveN3z86dHUd9l05B0U83so73zgEHDXjx+Jo1J5+cTxSgi87AylTLakrLn2"
        "8QLj7Hw/ALLlZPDW21tSZsYAfkbrDCkNXvsZXTuuTebGMvDQyuT1Dc1M3ckHaj/xEeJiyg4XH7mp"
        "vodm+0ShcosS0u8/6q/Rzhmfydpx03KDJpPa6UEAiXegD0sqmxGDF0sfcnjn6hV62aGFaYKWlDWk"
        "l67W0L6hvTM49HEN8tXHG/rsreun3cTUfrLduSWwf/uVb90E/NYteclNI60Uf9RJL73J0A1N1jFT"
        "zYZuwGRgMqQm4OcnjDQmQ2bIGv9hTHqdUXNSO8y0rM14PP64HFsAj/mzV5Mx3e8GGGD+WzM7Yvjb"
        "I4ceAQrdDPM+2/PEbClGnTcL0hmoZY067eLAmyomwVX+BMhE+VTdw2jucT5AO92eh6QH46iEoCZZ"
        "QCKpPfwLafkg6AhFXJxo7CdRh4q/e6H1SwNZvtv2rn/ujAFYnAUyTOenbSKQtQ/gaJPAi/KZnwAy"
        "ZA2nGzVZvQBkUmd+cFMTBmh93vz8/b41gzEZV4/0kKPsYv7IFgtcO4HoKT6+9haOajdU+CTDNeqw"
        "IBt1CGc7rMB0lIHj+4M2cLTTJsNppEe2GrIW00T6TOpqIMgFmdUar9at+9/zW8F4U0xjTl7lQPT8"
        "dYb0j3xf/UBaBHppa7G/mESaM6bxU5+cHzvuZ/Sg094hwb3aeVmNhOq/1BOi5E/uNHjpHb0htN2g"
        "7XFTOVukhgXpNKAffjXB/mJS1hzHx9pHV0jN1fbaN6TBnvL8F1/xZzucdgdIbKpscuO/qxb1JkPW"
        "XIf2staoNWoOOf6W86KcswdwUi/IarbEZGhnyJAtN1i9dLw2eFx7CciFce+G/nP4vp4cUUYJgP6u"
        "bShbzI/0ryyn8VGTQZtp2g0V/qjr6Jw2qx2Yq1/8cM3Bh+M0SJSQGa/4wO9vebp96Ap4jtdBM0jm"
        "ZeYDDWP4GQ2+7upy8dcGDpUnXPnUhGGjXLOvubKc7lq7sCMDbIYy7HBu22OV/vHtqaDt8HrcIRnN"
        "T9siGAiLEFnLf+d9L9yXQrXKxvhqxjLVm5p2mpH/aquB9ou/euB1lKvh3nbUWRmVSyuJnR8vPxtP"
        "AVIZ8E4Z9ejqoa4l71x9IyyjUU33xpH7EUlAvvCWm9/zs3/8M8iJybaqAALDJRyyrI6n/jB6EP/A"
        "uMK7o4mKbZP+JQDRk5Gg+vacnxyy6w4Gts6GXWuiyLpmSY+h0W3ZqxZ6yNoh0XvdB+gRMih9qrve"
        "2bxlC2zB47UDXw1TA057R+8YEBDIuvSth8emB8e8JMMvarU1AVDDKcSC85ND60elyaRlFLXubPb1"
        "jHs6YGXFCQkQHCJq/tnby8wGomdW039tePtLYMwZMJ08b+8wY3h8mCHxrjYxidZaji98dMyEebbo"
        "9EbIYhxRLn9EHjjh8FmX5rjDyCH2VVkI/jjjlfxrRlPt4AZAvOgTIIJwzQK9/yB+deXIrb9VucM6"
        "MovztGlXexida6eDselgSE7rQQZ6VuM0jCsWwAPODA2nABQ2lLBjSv7DrDROGhjv9EsaqTHIg1Ad"
        "fuGDYt7A1vJj717q/4XG9ZnTgK8MxuodX01TY6BdrVE7Lv2iMX560Dfqh68dTmMKddI3/IGuopht"
        "DGqHicUT7Evvy7tnG7UZeX2j4zIBfMPhqyDCqNuBEMGdajsCDq196i0vCxumk1LnKxVkwCO3P+iD"
        "7hxqjdpxA2SYdy5mfJTBT0QRpg9daxylXA3Lr4gHDw1z1V0k/rirO0m9IcFLd30VNeF95wghEEiv"
        "CUwmevKm6F/hU2/RZLKGweAkUntaZJj+5kNI7XMwDcNM5SLZeXysMY4zlcF2ovX56yWQyd0fKubr"
        "yzqZTc1Ylg06TDXxVUNK1gDtqgiKEnq9E59FlE4Hrz77zKefetfXDrbNIj+Y4Qezga0pVFa+yUwm"
        "da1BRmYYn8YHLQny1Y/9dXC9k9pMI/WQubWY3zOtnj7STaMm8U7WssZYNZF5t6EQzSF6w8pQDqAn"
        "1bS47xff8UcYjHf4SmkYzJK3aZsfzmROE4DBeHkYTM3hdKYxXhqfNcZc8Mtxkdb3POCeaHQ7TIaR"
        "aAYDDxzXUlcypR2vOCSi7qXthCADBN5pTv+iEGXv02S6UhfOQBZnpOCddrpRcwaduTHvQA7oOZaP"
        "g84Cf5zBlgvGeZulSOI95fTOoxdWjG6gnXfSz2iDcWh01gm/c59CdE+5ff0CuV18VpQZhqtt6cLo"
        "6eu1RHcQ5ftvTFLgB37z5/AO0Z9hMhPLEwyMwgnHheGzF+qzDDjbNcHWGWWj8lgxO3uh5txomEmd"
        "IXXWeHW1RupwoNXgN3dIH+aVWR4AGMgRPSGnJ1JqGztT8vGVV5Fy02++P8NAvzcsyOPIgdDsmKLv"
        "Go37acKc9S/ZImHvrpDzU09kzuQNLbs9LWfIMmMy8GRSa4dH4r7nNfUVneWQh2ejXHy2Shi72tIk"
        "Kr5wB60GaGeufsURWXdBvbjp+vffpZE1mYH0mIXGmNR9+0kgM7jbptmbQ0SUFXf648jt5UxtsL0m"
        "lF5Wo8+hq7WZH/Q33myb4VLVb8ogUp1ohIhm6CuBlSYTauDdz/y8mVajP+fqrm2cZGMsSOOzhf4T"
        "pm/AxojxcByiMj+8fdI7/9WayRaDVzecNwtOZ3iDz5Ba6obDu+src2c4tZ7OqQXtaMIq/zJ9O+AM"
        "3tX47NLYex1OH1t3NIx3ZNUiYdDp41ousTD4l8ix9qShj2ey5qTW2iF9oB3HR7szUw1ZdIa0s6Ax"
        "mXT+u0nKkTBvZ2QGYOdyQkt5l62Ol60d0UgG9Ww3+LyetSO/pJdjGdJ7P+aZ0Q0DbrrWQC7AeKYb"
        "g4PAQmMMXA1M6MmkycgMHsgN+IY2ZFIquz430rtSJRlKLCKKYHl21JRIjG5owPhsRWpMNxqzkEkj"
        "azMLTqMdx31DjpkxoO4koKVx44NjLBz3x6WGrNXA1BYaG1l8UlObzjKcz45jEDDg7+ykJQs/295Z"
        "MkD4hQ94J2sN7WUGop/KryV1NuhX8rZNKWtO6Gfne+TdDowPfGYqJ4RZ6q/WhZUjwiG2u0qrfu97"
        "Ekwm+7emMctOlCTxcsNXSjI8f2deHS8kesirvP7OYUOy5pogQmhS7aaFefWnvbdGJ2c8QhY5orfI"
        "q/TMqglhXRObwjsGEjCZvG5qt1dWlECZ6jAHovL8xaOGuJjS/mv/ftIxNDzbVbj9xayDIVtMwtDw"
        "lIY48Q75ximQE5PIiSmNKoiTagzhGxNT2qbxCTdki1m6htN23Ilal6jX9JWzEp3Z0yPQxn7O5lFT"
        "hJSPPFYAat2x5cfzKW1TyyRDhZ11xruh4dS9cQpMnGBVooZTIE4gTos4wTdqTuo4UWega4ITTk6k"
        "8YmGdto7OWCTjK4fmTpw1Mj9lLMGUaiQTfkFuQhphnJx4ouPIiecnDjetf/EJFjdte7YvXt9aqhI"
        "1f5EO9yODDdBMW/nLQlq/V6dqQzkqIyLE06azNgTjQnnlT0K5/YXk3iSmEwMSd1lJakdXWlQ6wzD"
        "dglZPhfi50dfmfr5fVfjsECmdheTuDgdNsOTDCV07UtVCviMoVl3pus613Wdz1jcl6rhedIbHf7c"
        "AY7CZ/apRGknJxL2TQ4NT7oBo+TA8kQySpHaXtqnoHcQiChXGiMlkp5y751eTjCRyt04WSTsmxw4"
        "4Rb3F8h1R9cwFRKVswcoRiUo4mLWgdUSdUJqJ7epxLsJaU843AFO4M8MDbubV084OWCy1Pa1w6/a"
        "CAjKWaPzngFXPLin9OY1eRjK7jv3S1VkqAMnHDrBxEfhDZPQVVB02d0Mkyq7G+IiLWadcUC6mxMZ"
        "GKOKo5ja1P7CgS7S0cYbT984NaSv0g4w2dxItLwJAcGyGyiBwjduzfUB2TRcM75GGheTmCLp2pd6"
        "JyeSAwmzwMRRgEU0djbJgKEMUAY1nKbDDqSyxSS4gYmjQyYzdtbtvrWIJ8dyeLJSOlknZbSaecui"
        "EZeACGWtV0D4aViN5MT60XljrM+K1CInZrOEePc+Y9YBhr3POlyw2hgDan02OzOvzdBEcfQz+5AD"
        "xSSL6kA82zCTkSrqqq81o4wFMNvnws0skCNNEGGZO0Uo0jfcAhFXH3ecOcAJN1SNAye9UwXE1WiX"
        "6HOgBq+feV24G5J1JycmYXFCJWSsz5v4hAN/pnBa+1cTzuwR4UnCl4REy5diYTosaIpShKBqN01N"
        "MKoq7HbT2H+isX/3CYezKQeKSTk8Cee2QZyo/RRK7Ut3hTecP4bvysDPG2WTNAOTGUhGXUXuTI7l"
        "uS9EWeRYvwp9y5KRYhMCJZQRNKOzu1/2adDNCM4Mke7uOuG4d2BUZgOzDhiyiXZsy5A7smxoUft0"
        "3TmtzgBd2hmwaeIdZEPGznvnTCZ6nvTQXXL2ej0z0RQKKWhGfRsJIRUtdHUurGgtL0nN9PQp8H8F"
        "i4kdNdIvqvjAsIMsWyzU6NDQDolKYdhnzjl8tqiloRg1cVxMZlkXyCHL7JkujbptT9463mQ1L8+n"
        "o9vSSNVh64xPiDpmUKWK8x4BTcFJUV5tWzNBa5wnrsG/XytLkcaJ05bUOw6ccKZ9XArzwykEr0yp"
        "YtMSyIbWHXRNQDHrpJf7KYLtq9lLjlzDTmDPg4T5+LG95bHx4oIIKS6Gl+mBFVV6VCtnxt02ne78"
        "mwkK4uSoieP1zGSZUbFUJxwZXesS4oR51HCaoobTJGPIO1iccIa4SN1EA28USSaLtw58nQs7gKCs"
        "TgKZHhcolkbaWTUdTVic9hBDuAr6GLmYADVwwhl/1GA8MhtKlE2Md7xhEqTNAHljBl03ZsBiDalR"
        "B4r5Ew7ma42B4XQ9w+d3HwT0zpnK7AtaXk4HEIVz/Vs3CWFYXhg5uWsaWrlg4yCPxZ2ro6k0vrGf"
        "0cmu4UkWByy7UypDu1MKCVK73aPztkjI5ETDs7i/a3jWqaE9z9yBgINeQH1D6MJWwOxoumOzHiBa"
        "fmImrGyMPQ+2qTN/nqt3frrmhhLiAyTgz7htkMYxFAZQ0gDqQKGIE7h3wnnpU28gAScX9zcPA5EI"
        "c7VHwZ6UuGAcgJ0P2c16IA8JVStnT8peVH0msMAz2Y77R12PkcNTtXs1u2oz1Uwg3UABEBcqUcNp"
        "nNgUbAZ6vuYwytj59UYtNXBUA6LrUHnkPQpQMagIYFr0EC73baJAmUcSCmXniwcZj2KAbx6cpebT"
        "oH6ip1HzbtdXIZo0vlFr+3DUGeAMyk9i/Lx2SEa7LEU6K3fT0HHimxP27oMQfqPsdBPicjWkPpMH"
        "iey7pAcQj6YhPDitbCnGiZme5uhZJy0F17dW6ZZL8tQCNFG7J6QcBqj+Vs6GrOFGzVBs1TDrk076"
        "e0d1vL4yt+W+P7+W8Eh45CXNw0fKNATyaVHmBFD3VWZXRwZuEpxc2dJK7UzQ+ny9Rf3YuLMzGmXl"
        "sS6vmq/t/uJtHwXccEpcmLhIVXv/Qw1LbKpUTELG0DAeqZVN5K6llzS3HBTdOTTz/XJWATP1+kyd"
        "4nME7K5SWzelfNq7DDl+4V+3mOGLZRS1qFzr6QSZGphXh/zMGI9ngCpSOqdfFwoFxVGGvDQsYogp"
        "EohrR990BBn+A02gd7U5Dq0iaQagWuMbRzh0piWRgqkDvToF3HngLqJqowlPulwcR+4NSalcmJzg"
        "3uTo0akiTVjEYcziKKBtbJNk3sMn3ZYpyP3HqmNBQyClnCOchjoUutw8DEuxjSpmWoQCQg0sk90U"
        "Fmd3MiR63baGo9jbXEEanD+Qdg2nhcZUsZ9aeafRKk5i0nUJxWgKRw4eBtbK9dUJQR4xTQAaOz0t"
        "ynFOj1yGgCDMt7IaBtWNnUGwpF1+1UAjl07nZm0OfW550qAscbr1jEnZXIYsUKRZZhhNbYqKSbaE"
        "EOKgvPYJRLG5u1xKpW9rQlDOhqtY7EyPQkAfQGtW6szoDOO6QvSsqexre/EAdE4CiQEsCdiM1y76"
        "eZvGwAng4Mcmqu5dW6ULQH2mnQ9T2MsQANiGnVkFVU/rqAiLnTEe1hNZGfCmn8Q3tO9KKrAJoF51"
        "RHPuDalvDNhZ+aWxhl6UhYpJUFw7EeXvIPw6IWHu7TJQJxiH+gyK0yNtsJUQ5kBIML6XSl8Rx0Xy"
        "ZOeAPaklQ7pIknj3QGf4pwXAmYtAESJ1kXbZ9aH9y/GuuEgSWP/qhABESEQoItbvHe90NqhHrzq8"
        "sbjdYAEquex0FYXrVk00+2XlXHIRSTDSmt9UZ8fSfbc9OiNzpwFb8Fn1qpkqbJSzfXpV9OeCa9ki"
        "eORL/y5uTwJAEBex3bi51Nzm8+GKC9Go+MLMTiNKWS2ARdan4+Lk5pTMXY9wVfZQVE5pL1FFCnam"
        "k+Y+cEFGiAiiQ4SkN6mBIr0EQl3qamdpDZD3rDhIqg/VTlGcLvKrzyPqD7InVYUINzYHVBEDZd6a"
        "iZogei7oOPysBFUAyiYwevGZoEqJkIDuIx1OUZ2v4Bkoo06SfxuBUgD51tMa2DjMoVx9dH6DVKcP"
        "NlcfkVTJNkWqhlOyoM7JnMqneABIqlP+gp3Qc65gI6q2PVRKke5cDTfgVb8begBAdUSzU3YPbVzG"
        "y5kbmwHaqYlhBq3p6jMHwdYZVFzFQ+6E4oLeegHCSsajHChzwu2VX6gUHRnMxaUVwrMPmigRIVFY"
        "CbIQKM3nLHFsq+zbi4NjDNarqoPjYxIoEoK9qLhIktQ7suwszoEjp52ZEoq2Gmh2YJTBpi8U3Tgb"
        "q4PCak+TqJnTpBR5CYXaVbZFhHRvz2BmmAFYQB88D+xqpfF4eWxTAx6nNSzGaCDvnB0WVRTIDCKI"
        "8rDcGJQVNpfuNyEjPChaKWmVijyyUkajVQisdguNkWmg5xgJcUfUZc250Xyjhed83aBYifJwNcgp"
        "8/Yx1mFb+jbBFz1l5/jz5Uq8KS6CsmFOM++X7Rit1+9ciotULQOk9epVNULft/2ivXI1BIIrn+jX"
        "gR9ukoygXq3o0/FyOYE44WQwwQxffZ0Ol0BV2pliJk6u1Nalkx9hoATKMO8nDEKaHTs870mrY+EB"
        "1E42mNGW3WNVUl3Y3ADQWr3pq1rtzJfS4RRVpdYxEtp0V/fFZbcBT2nobL8BUHn+yogyF2V1FOwl"
        "OJ1SinJ1axtre9oPlK0Z4kTtabaPZ9x1EgjqEeVCWt0QQzFvIaKUbmcO4PpLQbjc96zG8xD8asRS"
        "GCDofA3Sc0tbZZaiP6QJnIrDaYKqo3NWAU0o0w4J0/qMtQkom4y2W9DlpfMK855nS3dZHS8kwkr8"
        "Q55dSlEKKEl1xYydHIOWAlAWUUI0Xa3oABhZLpLYphRbAbHpJB3XR1jmUU4pQi5xNsrpaEI2qYMm"
        "RBtDMY9ohnlZruJRI60UILXz2DAvUmAXkKBGYhLUVTOQ7LKpAigubLSYa0jtpVPp23vuIRAG5eqz"
        "R0p0qU770Eph81JIsed8CkBxtS3aftI2fYsyUXF7PJ3cZdUMnTVQVZaffYRWSEcxBO1vIH7ueK32"
        "MaLqPP0IlkWz6oGyzQS4enPlgiLZ1VPpwJO7WnB6z+aPJbD5rOMIKFd7RNQs2612KN4EvDPOrrTd"
        "RJvKyrFdrRTvbnhlCrCrldKO/6um4baigl2tVO28uOnb75SFvOdZCHS0boVAddJFB8koDzvD0GQb"
        "jTwxw65WambGFqoHw0qEOT2izAuVtOsUKcThaph3n9t5CaAoo+cOw2ZbHpttyJfzIA8pRbm6+aVm"
        "awb2rkZ031tB20OzmK/P2LS+2pNvYDBvi5RdLXlxZw5hHpUCuJIeKEWTCGSbACLf/PmVjoCqKpbN"
        "sgP//HSSslwkxTFWo46Rp0a2pnCybbcJ0aSZX1p/bS4CyEFSVudKlVeucnkJiuRkMwbU+J4mgFAW"
        "6Dk5TWBRu2yRnLxogbTqQQ455RWavtTBoD0Xhc1nWwOCzbIZAajXHINk196ZkZ7zKbvsvBVhGSdq"
        "GRI1EkfNhPZsWOTP922/m7HIqazivAdRPofqpbhEg3Zb9hjAyV17zh8D5vbYBFBxdB6UbaW7CoBi"
        "pj5zZaI/uwhCCAjzEMLnGiHi2SRRQeXXYq6eAhTt6Tetq10lRcpcNfaLJ22KsBvjPmoKaEYb96IM"
        "xaV+BQgBUaUXy5yNcGYRliXlrCGrQgBFKOptG/RZpmtBUqmD4sHKWEpfE4uefGt7AKswG4iYufkS"
        "S/LNnf1/Aa6zgwiAkfyjAAAAAElFTkSuQmCC"
    ),
}


# ============================================================= NIVEAU 1 : LES QUAIS DE L'ERDRE
def stage_erdtre():
    # ---- far : coucher de soleil sur l'Erdre, berge opposée, pont
    pal = [(255, 0, 255),
           (255, 176, 96),   # 1 ciel orangé bas
           (255, 214, 150),  # 2 ciel pêche
           (140, 170, 220),  # 3 ciel bleu haut
           (255, 240, 190),  # 4 soleil
           (90, 130, 95),    # 5 arbres lointains
           (55, 95, 70),     # 6 arbres proches
           (200, 175, 140),  # 7 maisons lointaines
           (150, 110, 95),   # 8 toits
           (235, 235, 240),  # 9 pont/clarté
           (90, 120, 165),   # 10 rivière claire
           (55, 80, 125),    # 11 rivière foncée
           (255, 200, 120),  # 12 reflet soleil
           (40, 60, 100),    # 12 ombres pont
           (255, 120, 90),   # 4 nuages roses
           (120, 150, 190)]  # nuages bleus
    SKY, SKY2, SKY3, SUN, TF, TN, MAISON, TOIT, PONT, EAU, EAU2, REFLET, OMBRE, NU, NUB = range(1, 16)
    im, d = make(pal)
    R = d.rectangle
    rng = random.Random(11)
    R((0, 0, W, 40), fill=SKY3)
    R((0, 40, W, 72), fill=SKY2)
    R((0, 72, W, 118), fill=SKY)
    for _ in range(5):  # nuages
        x, y = rng.randrange(8, 230), rng.randrange(6, 50)
        R((x, y, x + rng.randint(12, 24), y + 4), fill=NU)
        R((x + 3, y - 2, x + 16, y + 1), fill=NUB)
    R((206, 56, 226, 76), fill=SUN)  # soleil
    R((214, 64, 218, 68), fill=SUN)
    # berge opposée : rangée d'arbres + maisons
    R((0, 108, W, 130), fill=TF)
    for x in range(0, W, 18):
        h = rng.randint(10, 22)
        R((x, 118 - h, x + 12, 122), fill=TN)
        R((x + 2, 108, x + 9, 116), fill=TN)
    bx = 0
    while bx < W:  # maisons lointaines
        bw = rng.randint(30, 52)
        R((bx, 100, bx + bw, 122), fill=MAISON)
        R((bx + 2, 96, bx + bw - 2, 102), fill=TOIT)
        for wx in range(bx + 4, bx + bw - 6, 10):
            R((wx, 104, wx + 5, 109), fill=(255, 232, 180))
        bx += bw
    # pont au fond
    R((40, 86, 96, 92), fill=PONT)
    R((150, 86, 216, 92), fill=PONT)
    R((60, 74, 66, 90), fill=PONT)
    R((186, 74, 192, 90), fill=PONT)
    R((40, 90, 96, 96), fill=OMBRE)
    R((150, 90, 216, 96), fill=OMBRE)
    # église Saint-Joseph : tour, flèche, horloge (ref. photo)
    R((10, 66, 30, 122), fill=MAISON)
    R((12, 60, 28, 66), fill=TOIT)
    R((16, 48, 24, 60), fill=TOIT)
    R((19, 42, 21, 48), fill=TOIT)
    R((19, 38, 21, 42), fill=PONT)          # croix
    R((15, 72, 25, 80), fill=PONT)          # horloge
    R((19, 74, 21, 79), fill=OMBRE)         # aiguilles
    R((18, 108, 22, 122), fill=OMBRE)        # porte
    # manoir de la Chantrerie (ref. photo)
    R((220, 84, 252, 122), fill=MAISON)
    R((218, 78, 254, 86), fill=OMBRE)        # toit gris
    R((224, 92, 230, 100), fill=PONT)
    R((236, 92, 242, 100), fill=PONT)
    R((248, 92, 252, 100), fill=PONT)
    R((232, 106, 240, 122), fill=TOIT)      # porte
    # rivière
    R((0, 122, W, H), fill=EAU)
    for y in range(126, 224, 8):  # ondulation
        for x in range(0, W, 40):
            R((x + ((y // 8) % 2) * 8, y, x + 22, y + 1), fill=EAU2)
    R((204, 122, 228, 210), fill=REFLET)  # reflet du soleil
    R((208, 128, 224, 200), fill=(255, 226, 150))
    # skiffs d'aviron sur l'Erdre (ref. photo, écho au boss Le Rameur)
    for x, y in ((28, 132), (140, 148), (196, 168)):
        R((x, y + 6, x + 24, y + 9), fill=TOIT)      # coque
        R((x + 4, y, x + 8, y + 6), fill=OMBRE)      # rameur 1
        R((x + 13, y, x + 17, y + 6), fill=OMBRE)     # rameur 2
        R((x - 2, y + 4, x + 4, y + 5), fill=EAU2)   # avirons
        R((x + 20, y + 4, x + 26, y + 5), fill=EAU2)
        R((x - 6, y + 9, x + 30, y + 10), fill=EAU2) # sillage
    save(im, "cour_far", False)

    # ---- near : quai, rambardes bois, bancs, bateau amarré
    pal2 = [(255, 0, 255),
            (168, 158, 148),  # 1 pierre du quai
            (140, 132, 124),  # 2 joints
            (196, 186, 176),  # 3 pavé clair
            (110, 80, 55),    # 4 bois
            (150, 112, 72),  # 5 bois clair
            (60, 55, 52),    # 6 ombre
            (90, 110, 130),  # 7 bateau coque
            (220, 225, 230), # 8 mât/blanc
            (230, 170, 70),  # 9 lampion
            (95, 125, 90),   # 10 pot de fleurs vert
            (235, 120, 120), # 11 fleurs
            (180, 175, 170), # 12 lampe
            (250, 240, 190), # 13 lumière
            (105, 98, 92),   # 14 bord pierre
            (152, 144, 136)]  # 15 pavé foncé (contraste faible)
    PIERRE, JOINT, PAVE, BOIS, BOIS2, OMB, COQUE, BLANC, LAMP, PLANTE, FLEUR, LAMP2, LUM, BORD, PAVE2 = range(1, 16)
    im, d = make(pal2)
    R = d.rectangle
    rng = random.Random(21)
    # arbre du quai (ref. photo : chemin bordé d'arbres)
    R((16, 108, 22, 146), fill=BOIS)          # tronc
    R((6, 88, 34, 110), fill=PLANTE)          # feuillage
    R((10, 80, 30, 92), fill=PLANTE)
    R((14, 84, 26, 90), fill=PLANTE)
    # quai (sol) à partir de la rangée 158
    R((0, 158, W, H), fill=PIERRE)
    for y in range(158, H, 8):  # pavés
        for x in range(0, W, 16):
            if (x + y) % 32 == 0:
                R((x + 1, y + 1, x + 14, y + 6), fill=PAVE)
            else:
                R((x + 1, y + 1, x + 14, y + 6), fill=PAVE2)
    R((0, 158, W, 160), fill=BORD)
    R((0, 250, W, 252), fill=OMB)
    # rambardes en bois le long du quai (au-dessus du sol, décor de fond)
    R((0, 146, W, 152), fill=BOIS)
    R((0, 146, W, 147), fill=BOIS2)
    for x in range(4, W, 24):
        R((x, 142, x + 4, 158), fill=BOIS2)
        R((x, 142, x + 1, 158), fill=BOIS)
    # bancs
    for bx in (28, 150):
        R((bx, 138, bx + 36, 143), fill=BOIS2)
        R((bx, 138, bx + 36, 139), fill=BOIS)
        R((bx + 2, 143, bx + 5, 152), fill=OMF2 if False else BOIS)
        R((bx + 31, 143, bx + 34, 152), fill=BOIS)
    # bateau amarré à droite
    R((196, 130, 250, 152), fill=COQUE)
    R((200, 126, 246, 132), fill=BLANC)
    R((218, 92, 221, 130), fill=BLANC)   # mât
    for ly in (100, 112, 124):            # lampions
        R((206, ly, 214, ly + 6), fill=LAMP)
        R((222, ly + 2, 230, ly + 8), fill=LAMP)
    # pots de fleurs
    for px_ in (60, 110):
        R((px_, 148, px_ + 8, 156), fill=PLANTE)
        R((px_ + 1, 144, px_ + 7, 149), fill=FLEUR)
    # lampadaire
    R((124, 100, 128, 146), fill=LAMP2)
    R((116, 94, 136, 100), fill=LAMP2)
    R((120, 96, 132, 98), fill=LUM)
    save(im, "cour_near", True)

# ============================================================= NIVEAU 2 : LE MARCHÉ DU LINOT
def stage_marche():
    # ---- far : mairie/église + maisons + ÉCOLE + place
    pal = [(255, 0, 255),
           (150, 192, 235),  # 1 ciel matinal
           (205, 228, 250),  # 2 ciel clair
           (235, 235, 240),  # 3 nuages
           (205, 190, 165),  # 4 pierre
           (170, 155, 135),  # 5 pierre ombre
           (120, 95, 80),    # 6 toits
           (95, 125, 90),    # 7 arbres
           (60, 90, 65),     # 8 arbres sombres
           (100, 140, 200),  # 9 volets
           (240, 240, 245),  # 10 églité/blanc
           (200, 60, 55),   # 11 bannières rouges
           (240, 200, 80),  # 12 doré
           (150, 150, 158), # 13 gris ardoise
           (255, 246, 214), # 14 soleil mur
           (90, 75, 65)]    # 15 bois
    SKY, SKY2, NU, PIERRE, PIERRE2, TOIT, ARB, ARB2, VOLET, EGL, BAN, DORE, ARDOISE, MUR, WOOD = range(1, 16)
    im, d = make(pal)
    R = d.rectangle
    rng = random.Random(5)
    R((0, 0, W, 58), fill=SKY)
    R((0, 0, W, 24), fill=SKY2)
    for _ in range(5):
        x, y = rng.randrange(10, 220), rng.randrange(4, 30)
        R((x, y, x + rng.randint(14, 26), y + 4), fill=NU)
    # rangée de maisons de ville
    bx = 0
    while bx < W:
        bw = rng.randint(34, 58)
        R((bx, 60, bx + bw, 130), fill=PIERRE)
        R((bx, 56, bx + bw, 62), fill=TOIT)
        for wy in range(66, 122, 16):
            for wx in range(bx + 4, bx + bw - 8, 14):
                R((wx, wy, wx + 9, wy + 9), fill=MUR)
                R((wx, wy, wx + 9, wy + 2), fill=VOLET if rng.random() < 0.5 else ARDOISE)
        R((bx, 128, bx + bw, 130), fill=PIERRE2)
        bx += bw
    R((0, 130, W, H), fill=PIERRE2)   # mur bas de la place
    R((0, 130, W, 133), fill=PIERRE)
    # église/beffroi central à flèche pointue (Saint-Jo, ref. photo)
    R((96, 20, 140, 66), fill=EGL)
    R((106, 10, 130, 24), fill=ARDOISE)     # clocher
    R((110, 4, 126, 10), fill=ARDOISE)      # flèche
    R((114, 0, 122, 4), fill=ARDOISE)        # pointe
    R((100, 66, 136, 70), fill=PIERRE2)
    R((108, 30, 128, 44), fill=MUR)      # horloge
    R((112, 34, 124, 40), fill=ARDOISE)
    # arbres
    for tx in (16, 180, 236):
        R((tx, 92, tx + 22, 130), fill=ARB)
        R((tx + 3, 84, tx + 18, 96), fill=ARB2)
        R((tx + 9, 128, tx + 12, 138), fill=WOOD)
    # bannières de marché
    for fx in range(8, W, 34):
        R((fx, 108, fx + 18, 116), fill=BAN if (fx // 34) % 2 == 0 else DORE)
        R((fx, 116, fx + 18, 118), fill=WOOD)
    # panneau ÉCOLE LE LINOT
    R((150, 118, 214, 132), fill=WOOD)
    R((153, 121, 211, 129), fill=MUR)
    R((180, 124, 184, 130), fill=WOOD)
    save(im, "couloir_far", False)

    # ---- near : étals rayés, caisses de fruits, parasols
    pal2 = [(255, 0, 255),
            (120, 80, 55),    # 1 bois étal
            (160, 115, 70),   # 2 bois clair
            (225, 60, 60),    # 3 store rouge
            (245, 240, 235),  # 4 store blanc
            (70, 62, 55),     # 5 ombre
            (240, 200, 70),   # 6 fruits jaunes
            (215, 95, 60),     # 7 oranges
            (190, 60, 70),    # 8 pommes
            (120, 180, 90),   # 9 légumes verts
            (170, 175, 185),  # 10 caisses
            (205, 200, 195),  # 11 sol clair
            (150, 148, 145),  # 12 sol joints
            (168, 164, 158),  # 13 sol foncé (contraste faible)
            (250, 180, 80),   # 14 pain
            (230, 230, 235)]  # 15 nappe
    BOIS, BOIS2, STO, STOB, OMB, FJ, FO, FP, LEG, CAISSE, SOL, JOINT, SOL2, PAIN, NAPPE = range(1, 16)
    im, d = make(pal2)
    R = d.rectangle
    rng = random.Random(7)
    # sol : place pavée
    R((0, 156, W, H), fill=SOL)
    for y in range(156, H, 10):
        for x in range(0, W, 20):
            if (x + y) % 40 == 0:
                R((x + 1, y + 1, x + 18, y + 8), fill=SOL2)
    for y in range(160, H, 10):
        R((0, y, W, y + 1), fill=JOINT)
    R((0, 156, W, 158), fill=OMB)
    # étals de marché
    for sx in (6, 96, 186):
        # auvent rayé
        for i in range(9):
            col = STO if i % 2 == 0 else STOB
            R((sx + i * 7, 118, sx + i * 7 + 7, 126), fill=col)
        R((sx, 124, sx + 63, 128), fill=OMB)
        # table + nappe
        R((sx + 2, 132, sx + 60, 144), fill=BOIS)
        R((sx + 2, 132, sx + 60, 136), fill=NAPPE)
        # caisses de fruits
        for cx in (sx + 4, sx + 24, sx + 44):
            R((cx, 122, cx + 14, 132), fill=CAISSE)
            kind = rng.choice([FJ, FO, FP, LEG])
            for i in range(3):
                R((cx + 2 + i * 4, 124 + (i % 2), cx + 4 + i * 4, 126 + (i % 2)), fill=kind)
        # pieds
        R((sx + 4, 144, sx + 7, 156), fill=BOIS2)
        R((sx + 56, 144, sx + 59, 156), fill=BOIS2)
    # panneau "BURGERS" posé (teaser du but)
    R((30, 146, 86, 156), fill=NAPPE)
    R((34, 138, 82, 146), fill=BOIS2)
    R((38, 141, 78, 143), fill=STO)
    # cageots au sol
    R((140, 148, 168, 158), fill=CAISSE)
    R((144, 150, 152, 154), fill=LEG)
    R((156, 150, 164, 154), fill=FO)
    # pain
    for bx in (216, 232):
        R((bx, 148, bx + 12, 158), fill=PAIN)
        R((bx + 2, 150, bx + 10, 152), fill=BOIS2)
    save(im, "couloir_near", True)

# ============================================================= NIVEAU 3 : LA RUE DES COMMERCES
def stage_rue():
    # ---- far : façades de boutiques (KEBAB, brasserie UFO, enseignes)
    pal = [(255, 0, 255),
           (150, 175, 205),  # 1 ciel crépuscule
           (105, 120, 165),  # 2 ciel haut
           (230, 220, 190),  # 3 façade beige
           (195, 170, 150),  # 4 façade ombre
           (160, 90, 70),    # 5 brique
           (70, 75, 95),     # 6 devanture sombre
           (255, 210, 80),   # 7 enseigne jaune (UFO)
           (225, 70, 60),    # 8 enseigne rouge (KEBAB)
           (240, 240, 245),  # 9 néons blancs
           (120, 200, 120),  # 10 néon vert
           (90, 80, 75),     # 11 store baissé
           (250, 190, 90),   # 12 lumière vitrine
           (180, 180, 188), # 13 devanture métal
           (255, 140, 60),   # 14 orange néon
           (60, 62, 80)]     # 15 nuit
    SKY, SKY2, FAC, FAC2, BRIQ, DEV, EJA, ERO, NEB, NEG, STORE, LUM, METAL, NEO, NUIT = range(1, 16)
    im, d = make(pal)
    R = d.rectangle
    rng = random.Random(31)
    R((0, 0, W, 44), fill=SKY)
    R((0, 0, W, 18), fill=SKY2)
    for _ in range(4):  # fenêtres immeubles illuminées
        x, y = rng.randrange(10, 230), rng.randrange(4, 24)
        R((x, y, x + 4, y + 3), fill=EJA)
    # immeubles haussmanniens
    bx = 0
    while bx < W:
        bw = rng.randint(46, 70)
        R((bx, 36, bx + bw, 150), fill=FAC if rng.random() < 0.5 else FAC2)
        R((bx, 32, bx + bw, 38), fill=METAL)
        for wy in range(44, 96, 18):
            for wx in range(bx + 5, bx + bw - 10, 16):
                R((wx, wy, wx + 10, wy + 11), fill=SKY2)
                if rng.random() < 0.5:
                    R((wx + 1, wy + 1, wx + 4, wy + 4), fill=LUM)
        R((bx + 2, 96, bx + bw - 2, 150), fill=DEV)  # rez-de-chaussée
        bx += bw
    # fresque de quartier sur une façade (ref. photo)
    R((96, 44, 148, 92), fill=FAC)
    R((104, 52, 122, 66), fill=ERO)
    R((124, 58, 140, 74), fill=NEG)
    R((108, 70, 126, 84), fill=EJA)
    R((128, 48, 138, 56), fill=NEB)
    R((0, 150, W, H), fill=NUIT)     # chaussée au fond
    R((0, 150, W, 154), fill=METAL)  # trottoir opposé
    for x in range(0, W, 36):        # marquage central
        R((x, 190, x + 16, 196), fill=LUM)
    for x in range(6, W, 48):        # reflets de vitrines sur la chaussée
        R((x, 210, x + 20, 212), fill=NEO)
    # enseigne MICROBRASSERIE UFO
    R((12, 100, 88, 116), fill=DEV)
    R((14, 100, 86, 114), fill=EJA)
    R((20, 104, 80, 110), fill=NEB)
    R((16, 116, 84, 118), fill=EJA)                     # halo néon UFO
    # terrasse de la brasserie, côté opposé (ref. photo)
    R((20, 140, 40, 146), fill=LUM)
    R((28, 146, 32, 150), fill=NUIT)
    R((46, 142, 58, 148), fill=LUM)
    R((50, 148, 54, 150), fill=NUIT)
    # TATA BO BUN (enseigne colorée, ref. photo)
    R((92, 98, 138, 114), fill=ERO)
    R((95, 101, 135, 111), fill=NEB)
    R((95, 104, 135, 106), fill=NEG)
    R((99, 107, 131, 109), fill=EJA)
    R((95, 114, 135, 116), fill=NEG)                    # halo néon Tata Bo Bun
    # KEBAB
    R((144, 98, 196, 116), fill=ERO)
    R((148, 102, 192, 112), fill=NEB)
    R((146, 116, 194, 118), fill=ERO)                   # halo néon kebab
    # vitrine du burger (le but !) — enseigne burger
    R((200, 98, 252, 150), fill=METAL)
    R((204, 102, 248, 130), fill=LUM)
    R((214, 108, 238, 120), fill=ERO)      # burger enseigne
    R((222, 112, 230, 116), fill=NEB)
    R((216, 104, 236, 122), fill=DEV)
    # BIBLIOTHÈQUE 1001 PAGES (enseigne à livres, ref. photo)
    R((206, 84, 246, 94), fill=NEG)
    R((209, 87, 243, 91), fill=NEB)
    for bx, bc in ((212, ERO), (218, EJA), (224, ERO), (230, EJA), (236, ERO)):
        R((bx, 88, bx + 3, 91), fill=bc)   # tranches de livres
    save(im, "cantine_far", False)

    # ---- near : trottoir, scooter, panonceaux, feux
    pal2 = [(255, 0, 255),
            (195, 190, 185),  # 1 trottoir
            (165, 160, 156),  # 2 joints
            (140, 138, 140),  # 3 bordures
            (60, 62, 75),     # 4 scooter
            (200, 55, 55),    # 5 scooter rouge
            (235, 235, 240),  # 6 casier vélo
            (255, 230, 120),  # 7 passage piéton
            (85, 85, 95),     # 8 poubelle
            (170, 130, 85),   # 9 sable/pierre
            (100, 100, 110),  # 10 poteau
            (240, 200, 80),   # 11 feu orange
            (90, 160, 90),    # 12 feu vert
            (150, 90, 60),    # 13 brique potelet
            (215, 210, 205),  # 14 caniveau
            (70, 70, 78)]     # 15 ombre
    TROT, JOINT, BORD, SCOOT, SCOOT2, VELO, PIETO, POUB, SABLE, POTEAU, FORANGE, FVERT, BRIQ, CANI, OMB = range(1, 16)
    im, d = make(pal2)
    R = d.rectangle
    rng = random.Random(41)
    R((0, 156, W, H), fill=TROT)
    for y in range(160, H, 12):
        R((0, y, W, y + 1), fill=JOINT)
    for x in range(0, W, 32):
        R((x, 156, x, H), fill=JOINT)
    R((0, 156, W, 159), fill=BORD)
    R((0, 252, W, 254), fill=CANI)
    # passage piéton (petits trottants, éclairés)
    for x in range(24, 240, 24):
        R((x, 200, x + 14, 250), fill=PIETO)
    # scooter garé
    R((30, 130, 74, 152), fill=SCOOT2)
    R((34, 122, 46, 134), fill=SCOOT)
    R((52, 118, 56, 152), fill=SCOOT)
    R((20, 146, 30, 152), fill=OMB)      # roue
    R((70, 146, 80, 152), fill=OMB)
    R((44, 112, 50, 122), fill=SABLE)    # rétro
    # arceaux vélo
    for vx in (120, 136, 152):
        R((vx, 142, vx + 3, 158), fill=VELO)
        R((vx, 142, vx + 3, 143), fill=OMB)
    # poubelle
    R((200, 138, 218, 158), fill=POUB)
    R((198, 136, 220, 140), fill=OMB)
    # potelet + feu
    R((176, 118, 180, 158), fill=POTEAU)
    R((172, 108, 184, 120), fill=OMB)
    R((175, 110, 181, 116), fill=FVERT)
    R((175, 116, 181, 118), fill=FORANGE)
    # potelets brique
    for bx in (96, 216):
        R((bx, 148, bx + 4, 158), fill=BRIQ)
        R((bx - 2, 146, bx + 6, 149), fill=OMB)
    save(im, "cantine_near", True)

if __name__ == "__main__":
    stage_erdtre()
    stage_marche()
    stage_rue()
    # couches IA : remplacent les versions procédurales quand disponibles
    for name, b in AI_STAGES.items():
        im = Image.open(io.BytesIO(base64.b64decode(b)))
        assert im.size == (256, 256), f"{name}: {im.size} != 256x256"
        transparent_ok = name.endswith("_near")
        save(im, name, transparent_ok)
    print("stages v2 OK")
