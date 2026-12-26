; opening_data.s - what the openings show, made by font/make_opening.py. Do not edit: run the tool again.
; The formats: opening.s. MIT licence, see ../../LICENSE.

OPENINGS        equ 3
MOODS           equ 10
SHADES          equ 12                      ; the colours of a mood: ground, letters, sun, sea, low_sun, pale_sun, bright_sea, gleam, gleam_edge, line, dim_letters, dark_letters
SHADE_EDGE      equ 8
LAST_COLOURS    equ 58                      ; the colours of the last picture

opening_starts:
        dc.l    opening_steps_0
        dc.l    opening_steps_1
        dc.l    opening_steps_2
opening_steps_0:                        ; 232 frames: frames, colours (0: the same), picture (0: the same)
        dc.b    7,1
        dc.w    1
        dc.b    1,0
        dc.w    2
        dc.b    1,0
        dc.w    3
        dc.b    1,2
        dc.w    4
        dc.b    1,3
        dc.w    5
        dc.b    1,4
        dc.w    6
        dc.b    1,5
        dc.w    7
        dc.b    1,6
        dc.w    8
        dc.b    1,7
        dc.w    9
        dc.b    1,8
        dc.w    10
        dc.b    1,9
        dc.w    11
        dc.b    1,10
        dc.w    12
        dc.b    1,11
        dc.w    13
        dc.b    1,12
        dc.w    14
        dc.b    1,13
        dc.w    15
        dc.b    1,14
        dc.w    16
        dc.b    1,15
        dc.w    17
        dc.b    1,16
        dc.w    18
        dc.b    1,17
        dc.w    19
        dc.b    1,18
        dc.w    20
        dc.b    1,19
        dc.w    21
        dc.b    1,20
        dc.w    22
        dc.b    1,21
        dc.w    23
        dc.b    1,22
        dc.w    24
        dc.b    1,23
        dc.w    25
        dc.b    1,24
        dc.w    26
        dc.b    1,25
        dc.w    27
        dc.b    1,26
        dc.w    28
        dc.b    1,27
        dc.w    29
        dc.b    1,28
        dc.w    30
        dc.b    1,29
        dc.w    31
        dc.b    1,30
        dc.w    32
        dc.b    1,31
        dc.w    33
        dc.b    1,32
        dc.w    34
        dc.b    1,33
        dc.w    35
        dc.b    1,34
        dc.w    36
        dc.b    1,35
        dc.w    37
        dc.b    1,36
        dc.w    38
        dc.b    1,37
        dc.w    39
        dc.b    1,38
        dc.w    40
        dc.b    1,39
        dc.w    41
        dc.b    1,40
        dc.w    42
        dc.b    1,41
        dc.w    43
        dc.b    1,42
        dc.w    44
        dc.b    1,43
        dc.w    45
        dc.b    1,44
        dc.w    46
        dc.b    1,45
        dc.w    47
        dc.b    1,46
        dc.w    48
        dc.b    1,47
        dc.w    49
        dc.b    1,48
        dc.w    50
        dc.b    1,49
        dc.w    51
        dc.b    1,50
        dc.w    52
        dc.b    1,51
        dc.w    53
        dc.b    1,52
        dc.w    54
        dc.b    1,53
        dc.w    55
        dc.b    1,54
        dc.w    56
        dc.b    1,55
        dc.w    0
        dc.b    1,56
        dc.w    57
        dc.b    1,57
        dc.w    0
        dc.b    1,58
        dc.w    58
        dc.b    1,0
        dc.w    59
        dc.b    2,0
        dc.w    60
        dc.b    3,0
        dc.w    61
        dc.b    2,0
        dc.w    62
        dc.b    1,0
        dc.w    63
        dc.b    3,0
        dc.w    64
        dc.b    3,0
        dc.w    65
        dc.b    2,0
        dc.w    66
        dc.b    1,0
        dc.w    67
        dc.b    4,0
        dc.w    68
        dc.b    1,0
        dc.w    69
        dc.b    1,0
        dc.w    70
        dc.b    1,0
        dc.w    71
        dc.b    1,0
        dc.w    72
        dc.b    1,0
        dc.w    73
        dc.b    1,0
        dc.w    74
        dc.b    1,0
        dc.w    75
        dc.b    1,0
        dc.w    76
        dc.b    1,0
        dc.w    77
        dc.b    1,0
        dc.w    78
        dc.b    1,0
        dc.w    79
        dc.b    1,0
        dc.w    80
        dc.b    1,0
        dc.w    81
        dc.b    1,0
        dc.w    82
        dc.b    1,0
        dc.w    83
        dc.b    1,0
        dc.w    84
        dc.b    1,0
        dc.w    85
        dc.b    1,0
        dc.w    86
        dc.b    1,0
        dc.w    87
        dc.b    1,0
        dc.w    88
        dc.b    1,0
        dc.w    89
        dc.b    1,0
        dc.w    90
        dc.b    1,0
        dc.w    91
        dc.b    1,0
        dc.w    92
        dc.b    1,0
        dc.w    93
        dc.b    1,0
        dc.w    94
        dc.b    1,0
        dc.w    95
        dc.b    1,0
        dc.w    96
        dc.b    1,0
        dc.w    97
        dc.b    1,0
        dc.w    98
        dc.b    1,0
        dc.w    99
        dc.b    1,0
        dc.w    100
        dc.b    1,0
        dc.w    101
        dc.b    1,0
        dc.w    102
        dc.b    1,0
        dc.w    103
        dc.b    1,0
        dc.w    104
        dc.b    1,0
        dc.w    105
        dc.b    1,0
        dc.w    106
        dc.b    1,0
        dc.w    107
        dc.b    1,0
        dc.w    108
        dc.b    1,0
        dc.w    109
        dc.b    1,0
        dc.w    110
        dc.b    1,0
        dc.w    111
        dc.b    1,0
        dc.w    112
        dc.b    3,0
        dc.w    113
        dc.b    1,0
        dc.w    114
        dc.b    1,0
        dc.w    115
        dc.b    1,0
        dc.w    116
        dc.b    1,0
        dc.w    117
        dc.b    1,0
        dc.w    118
        dc.b    1,0
        dc.w    119
        dc.b    1,0
        dc.w    120
        dc.b    1,0
        dc.w    121
        dc.b    1,0
        dc.w    122
        dc.b    1,0
        dc.w    123
        dc.b    1,0
        dc.w    124
        dc.b    1,0
        dc.w    125
        dc.b    1,0
        dc.w    126
        dc.b    1,0
        dc.w    127
        dc.b    1,0
        dc.w    128
        dc.b    1,0
        dc.w    129
        dc.b    1,0
        dc.w    130
        dc.b    1,0
        dc.w    131
        dc.b    1,0
        dc.w    132
        dc.b    1,0
        dc.w    133
        dc.b    1,0
        dc.w    134
        dc.b    1,0
        dc.w    135
        dc.b    1,0
        dc.w    136
        dc.b    1,0
        dc.w    137
        dc.b    1,0
        dc.w    138
        dc.b    1,0
        dc.w    139
        dc.b    1,0
        dc.w    140
        dc.b    1,0
        dc.w    141
        dc.b    1,0
        dc.w    142
        dc.b    1,0
        dc.w    143
        dc.b    1,0
        dc.w    144
        dc.b    1,0
        dc.w    145
        dc.b    1,0
        dc.w    146
        dc.b    1,0
        dc.w    147
        dc.b    1,0
        dc.w    148
        dc.b    1,0
        dc.w    149
        dc.b    1,0
        dc.w    150
        dc.b    1,0
        dc.w    151
        dc.b    1,0
        dc.w    152
        dc.b    1,0
        dc.w    153
        dc.b    1,0
        dc.w    154
        dc.b    1,0
        dc.w    155
        dc.b    1,0
        dc.w    156
        dc.b    1,0
        dc.w    157
        dc.b    1,0
        dc.w    158
        dc.b    1,0
        dc.w    159
        dc.b    1,0
        dc.w    160
        dc.b    1,0
        dc.w    161
        dc.b    1,0
        dc.w    162
        dc.b    1,0
        dc.w    163
        dc.b    1,0
        dc.w    164
        dc.b    1,0
        dc.w    165
        dc.b    1,0
        dc.w    166
        dc.b    2,0
        dc.w    167
        dc.b    9,0
        dc.w    168
        dc.b    1,0
        dc.w    169
        dc.b    1,0
        dc.w    170
        dc.b    1,0
        dc.w    171
        dc.b    1,0
        dc.w    172
        dc.b    1,0
        dc.w    173
        dc.b    1,0
        dc.w    174
        dc.b    1,0
        dc.w    175
        dc.b    1,0
        dc.w    176
        dc.b    1,0
        dc.w    177
        dc.b    1,0
        dc.w    178
        dc.b    1,0
        dc.w    179
        dc.b    1,0
        dc.w    180
        dc.b    1,0
        dc.w    181
        dc.b    1,0
        dc.w    182
        dc.b    1,0
        dc.w    183
        dc.b    1,0
        dc.w    184
        dc.b    1,0
        dc.w    185
        dc.b    1,0
        dc.w    186
        dc.b    1,0
        dc.w    187
        dc.b    1,0
        dc.w    188
        dc.b    1,0
        dc.w    189
        dc.b    1,0
        dc.w    190
        dc.b    1,0
        dc.w    191
        dc.b    10,0
        dc.w    192
        dc.w    0
opening_steps_1:                        ; 232 frames: frames, colours (0: the same), picture (0: the same)
        dc.b    6,59
        dc.w    193
        dc.b    3,0
        dc.w    194
        dc.b    2,0
        dc.w    195
        dc.b    1,0
        dc.w    196
        dc.b    1,0
        dc.w    197
        dc.b    1,0
        dc.w    198
        dc.b    1,0
        dc.w    199
        dc.b    1,0
        dc.w    200
        dc.b    1,0
        dc.w    201
        dc.b    1,0
        dc.w    202
        dc.b    1,0
        dc.w    203
        dc.b    1,0
        dc.w    204
        dc.b    1,0
        dc.w    205
        dc.b    1,0
        dc.w    206
        dc.b    1,0
        dc.w    207
        dc.b    1,0
        dc.w    208
        dc.b    1,0
        dc.w    209
        dc.b    1,0
        dc.w    210
        dc.b    1,0
        dc.w    211
        dc.b    1,0
        dc.w    212
        dc.b    1,0
        dc.w    213
        dc.b    1,0
        dc.w    214
        dc.b    1,0
        dc.w    215
        dc.b    1,0
        dc.w    216
        dc.b    1,0
        dc.w    217
        dc.b    1,0
        dc.w    218
        dc.b    1,0
        dc.w    219
        dc.b    1,0
        dc.w    220
        dc.b    1,0
        dc.w    221
        dc.b    1,0
        dc.w    222
        dc.b    1,0
        dc.w    223
        dc.b    1,0
        dc.w    224
        dc.b    1,0
        dc.w    225
        dc.b    1,0
        dc.w    226
        dc.b    1,0
        dc.w    227
        dc.b    1,0
        dc.w    228
        dc.b    1,0
        dc.w    229
        dc.b    1,0
        dc.w    230
        dc.b    1,0
        dc.w    231
        dc.b    1,0
        dc.w    232
        dc.b    1,0
        dc.w    233
        dc.b    1,0
        dc.w    234
        dc.b    1,0
        dc.w    235
        dc.b    1,0
        dc.w    236
        dc.b    1,0
        dc.w    237
        dc.b    1,0
        dc.w    238
        dc.b    1,0
        dc.w    239
        dc.b    1,0
        dc.w    240
        dc.b    1,0
        dc.w    241
        dc.b    1,0
        dc.w    242
        dc.b    1,0
        dc.w    243
        dc.b    1,0
        dc.w    244
        dc.b    1,0
        dc.w    245
        dc.b    1,0
        dc.w    246
        dc.b    1,0
        dc.w    247
        dc.b    1,0
        dc.w    248
        dc.b    1,0
        dc.w    249
        dc.b    1,0
        dc.w    250
        dc.b    1,0
        dc.w    251
        dc.b    1,0
        dc.w    252
        dc.b    1,0
        dc.w    253
        dc.b    1,0
        dc.w    254
        dc.b    1,0
        dc.w    255
        dc.b    1,0
        dc.w    256
        dc.b    1,0
        dc.w    257
        dc.b    1,0
        dc.w    258
        dc.b    2,0
        dc.w    259
        dc.b    2,0
        dc.w    260
        dc.b    8,0
        dc.w    261
        dc.b    1,0
        dc.w    262
        dc.b    1,0
        dc.w    263
        dc.b    1,0
        dc.w    264
        dc.b    1,0
        dc.w    265
        dc.b    1,0
        dc.w    266
        dc.b    1,0
        dc.w    267
        dc.b    1,0
        dc.w    268
        dc.b    1,0
        dc.w    269
        dc.b    1,0
        dc.w    270
        dc.b    1,0
        dc.w    271
        dc.b    1,0
        dc.w    272
        dc.b    1,0
        dc.w    273
        dc.b    1,0
        dc.w    274
        dc.b    1,0
        dc.w    275
        dc.b    1,0
        dc.w    276
        dc.b    1,0
        dc.w    277
        dc.b    1,0
        dc.w    278
        dc.b    1,0
        dc.w    279
        dc.b    1,0
        dc.w    280
        dc.b    1,0
        dc.w    281
        dc.b    1,0
        dc.w    282
        dc.b    1,0
        dc.w    283
        dc.b    1,0
        dc.w    284
        dc.b    1,0
        dc.w    285
        dc.b    1,0
        dc.w    286
        dc.b    1,0
        dc.w    287
        dc.b    1,0
        dc.w    288
        dc.b    1,0
        dc.w    289
        dc.b    1,0
        dc.w    290
        dc.b    1,0
        dc.w    291
        dc.b    1,0
        dc.w    292
        dc.b    1,0
        dc.w    293
        dc.b    1,0
        dc.w    294
        dc.b    1,0
        dc.w    295
        dc.b    1,0
        dc.w    296
        dc.b    1,0
        dc.w    297
        dc.b    2,0
        dc.w    298
        dc.b    1,0
        dc.w    299
        dc.b    1,0
        dc.w    300
        dc.b    1,0
        dc.w    301
        dc.b    1,0
        dc.w    302
        dc.b    2,0
        dc.w    303
        dc.b    2,0
        dc.w    304
        dc.b    2,0
        dc.w    305
        dc.b    15,0
        dc.w    306
        dc.b    1,60
        dc.w    0
        dc.b    1,61
        dc.w    0
        dc.b    1,62
        dc.w    0
        dc.b    1,63
        dc.w    0
        dc.b    1,64
        dc.w    0
        dc.b    1,65
        dc.w    0
        dc.b    1,66
        dc.w    0
        dc.b    1,0
        dc.w    307
        dc.b    1,0
        dc.w    308
        dc.b    1,0
        dc.w    309
        dc.b    1,0
        dc.w    310
        dc.b    1,65
        dc.w    311
        dc.b    1,67
        dc.w    312
        dc.b    1,68
        dc.w    313
        dc.b    1,0
        dc.w    314
        dc.b    1,69
        dc.w    315
        dc.b    1,70
        dc.w    316
        dc.b    1,71
        dc.w    317
        dc.b    1,0
        dc.w    318
        dc.b    1,0
        dc.w    319
        dc.b    1,0
        dc.w    320
        dc.b    1,0
        dc.w    321
        dc.b    1,0
        dc.w    322
        dc.b    1,0
        dc.w    323
        dc.b    1,0
        dc.w    324
        dc.b    1,0
        dc.w    325
        dc.b    1,0
        dc.w    326
        dc.b    1,0
        dc.w    327
        dc.b    1,0
        dc.w    328
        dc.b    1,0
        dc.w    329
        dc.b    1,0
        dc.w    330
        dc.b    1,0
        dc.w    331
        dc.b    1,0
        dc.w    332
        dc.b    1,0
        dc.w    333
        dc.b    1,0
        dc.w    334
        dc.b    1,0
        dc.w    335
        dc.b    1,0
        dc.w    336
        dc.b    1,0
        dc.w    337
        dc.b    1,0
        dc.w    338
        dc.b    1,0
        dc.w    339
        dc.b    1,0
        dc.w    340
        dc.b    1,0
        dc.w    341
        dc.b    1,0
        dc.w    342
        dc.b    1,0
        dc.w    343
        dc.b    1,0
        dc.w    344
        dc.b    5,0
        dc.w    345
        dc.b    1,70
        dc.w    346
        dc.b    1,0
        dc.w    347
        dc.b    1,69
        dc.w    348
        dc.b    1,68
        dc.w    349
        dc.b    1,67
        dc.w    350
        dc.b    1,0
        dc.w    351
        dc.b    1,65
        dc.w    352
        dc.b    1,66
        dc.w    353
        dc.b    1,0
        dc.w    354
        dc.b    1,0
        dc.w    355
        dc.b    1,0
        dc.w    356
        dc.b    1,0
        dc.w    357
        dc.b    1,65
        dc.w    358
        dc.b    1,0
        dc.w    359
        dc.b    1,67
        dc.w    360
        dc.b    1,68
        dc.w    361
        dc.b    1,69
        dc.w    362
        dc.b    1,70
        dc.w    363
        dc.b    1,0
        dc.w    364
        dc.b    1,71
        dc.w    365
        dc.b    1,0
        dc.w    366
        dc.b    12,0
        dc.w    367
        dc.w    0
opening_steps_2:                        ; 232 frames: frames, colours (0: the same), picture (0: the same)
        dc.b    2,72
        dc.w    368
        dc.b    4,0
        dc.w    369
        dc.b    2,73
        dc.w    0
        dc.b    2,74
        dc.w    0
        dc.b    2,75
        dc.w    0
        dc.b    2,76
        dc.w    0
        dc.b    2,77
        dc.w    0
        dc.b    2,78
        dc.w    0
        dc.b    4,79
        dc.w    0
        dc.b    2,80
        dc.w    0
        dc.b    2,81
        dc.w    0
        dc.b    2,82
        dc.w    0
        dc.b    2,83
        dc.w    0
        dc.b    2,84
        dc.w    0
        dc.b    2,85
        dc.w    0
        dc.b    2,86
        dc.w    0
        dc.b    2,87
        dc.w    0
        dc.b    2,88
        dc.w    0
        dc.b    2,89
        dc.w    0
        dc.b    2,90
        dc.w    0
        dc.b    2,91
        dc.w    0
        dc.b    2,92
        dc.w    0
        dc.b    2,93
        dc.w    0
        dc.b    2,94
        dc.w    0
        dc.b    2,95
        dc.w    0
        dc.b    2,96
        dc.w    0
        dc.b    2,97
        dc.w    0
        dc.b    2,98
        dc.w    0
        dc.b    2,99
        dc.w    0
        dc.b    2,100
        dc.w    0
        dc.b    2,101
        dc.w    0
        dc.b    2,102
        dc.w    0
        dc.b    2,103
        dc.w    0
        dc.b    2,104
        dc.w    0
        dc.b    2,105
        dc.w    0
        dc.b    2,106
        dc.w    0
        dc.b    2,107
        dc.w    0
        dc.b    2,108
        dc.w    0
        dc.b    2,109
        dc.w    370
        dc.b    2,110
        dc.w    0
        dc.b    2,111
        dc.w    0
        dc.b    2,112
        dc.w    0
        dc.b    2,113
        dc.w    0
        dc.b    2,114
        dc.w    0
        dc.b    2,115
        dc.w    0
        dc.b    2,116
        dc.w    0
        dc.b    2,117
        dc.w    0
        dc.b    2,118
        dc.w    0
        dc.b    2,119
        dc.w    0
        dc.b    2,120
        dc.w    0
        dc.b    2,121
        dc.w    0
        dc.b    2,122
        dc.w    0
        dc.b    2,123
        dc.w    0
        dc.b    2,124
        dc.w    0
        dc.b    2,125
        dc.w    0
        dc.b    2,126
        dc.w    0
        dc.b    2,127
        dc.w    0
        dc.b    2,128
        dc.w    0
        dc.b    2,129
        dc.w    0
        dc.b    2,130
        dc.w    0
        dc.b    2,131
        dc.w    0
        dc.b    2,132
        dc.w    0
        dc.b    2,133
        dc.w    0
        dc.b    2,134
        dc.w    0
        dc.b    2,135
        dc.w    0
        dc.b    2,136
        dc.w    0
        dc.b    2,137
        dc.w    0
        dc.b    2,138
        dc.w    0
        dc.b    2,139
        dc.w    0
        dc.b    2,140
        dc.w    0
        dc.b    2,141
        dc.w    0
        dc.b    2,142
        dc.w    0
        dc.b    2,143
        dc.w    0
        dc.b    2,144
        dc.w    0
        dc.b    2,145
        dc.w    0
        dc.b    2,146
        dc.w    0
        dc.b    1,147
        dc.w    0
        dc.b    1,0
        dc.w    371
        dc.b    2,148
        dc.w    0
        dc.b    2,149
        dc.w    0
        dc.b    2,150
        dc.w    0
        dc.b    2,151
        dc.w    0
        dc.b    2,152
        dc.w    0
        dc.b    2,153
        dc.w    0
        dc.b    8,154
        dc.w    0
        dc.b    2,155
        dc.w    0
        dc.b    2,156
        dc.w    0
        dc.b    2,157
        dc.w    0
        dc.b    2,158
        dc.w    0
        dc.b    12,159
        dc.w    0
        dc.b    2,160
        dc.w    0
        dc.b    2,161
        dc.w    0
        dc.b    2,162
        dc.w    0
        dc.b    2,163
        dc.w    0
        dc.b    2,164
        dc.w    0
        dc.b    2,165
        dc.w    0
        dc.b    2,166
        dc.w    0
        dc.b    2,167
        dc.w    0
        dc.b    2,168
        dc.w    0
        dc.b    2,169
        dc.w    0
        dc.b    2,170
        dc.w    0
        dc.b    2,171
        dc.w    0
        dc.b    2,159
        dc.w    0
        dc.b    2,0
        dc.w    372
        dc.b    6,0
        dc.w    373
        dc.w    0
opening_pictures:
        dc.l    opening_1
        dc.l    opening_2
        dc.l    opening_3
        dc.l    opening_4
        dc.l    opening_5
        dc.l    opening_6
        dc.l    opening_7
        dc.l    opening_8
        dc.l    opening_9
        dc.l    opening_10
        dc.l    opening_11
        dc.l    opening_12
        dc.l    opening_13
        dc.l    opening_14
        dc.l    opening_15
        dc.l    opening_16
        dc.l    opening_17
        dc.l    opening_18
        dc.l    opening_19
        dc.l    opening_20
        dc.l    opening_21
        dc.l    opening_22
        dc.l    opening_23
        dc.l    opening_24
        dc.l    opening_25
        dc.l    opening_26
        dc.l    opening_27
        dc.l    opening_28
        dc.l    opening_29
        dc.l    opening_30
        dc.l    opening_31
        dc.l    opening_32
        dc.l    opening_33
        dc.l    opening_34
        dc.l    opening_35
        dc.l    opening_36
        dc.l    opening_37
        dc.l    opening_38
        dc.l    opening_39
        dc.l    opening_40
        dc.l    opening_41
        dc.l    opening_42
        dc.l    opening_43
        dc.l    opening_44
        dc.l    opening_45
        dc.l    opening_46
        dc.l    opening_47
        dc.l    opening_48
        dc.l    opening_49
        dc.l    opening_50
        dc.l    opening_51
        dc.l    opening_52
        dc.l    opening_53
        dc.l    opening_54
        dc.l    opening_55
        dc.l    opening_56
        dc.l    opening_57
        dc.l    opening_58
        dc.l    opening_59
        dc.l    opening_60
        dc.l    opening_61
        dc.l    opening_62
        dc.l    opening_63
        dc.l    opening_64
        dc.l    opening_65
        dc.l    opening_66
        dc.l    opening_67
        dc.l    opening_68
        dc.l    opening_69
        dc.l    opening_70
        dc.l    opening_71
        dc.l    opening_72
        dc.l    opening_73
        dc.l    opening_74
        dc.l    opening_75
        dc.l    opening_76
        dc.l    opening_77
        dc.l    opening_78
        dc.l    opening_79
        dc.l    opening_80
        dc.l    opening_81
        dc.l    opening_82
        dc.l    opening_83
        dc.l    opening_84
        dc.l    opening_85
        dc.l    opening_86
        dc.l    opening_87
        dc.l    opening_88
        dc.l    opening_89
        dc.l    opening_90
        dc.l    opening_91
        dc.l    opening_92
        dc.l    opening_93
        dc.l    opening_94
        dc.l    opening_95
        dc.l    opening_96
        dc.l    opening_97
        dc.l    opening_98
        dc.l    opening_99
        dc.l    opening_100
        dc.l    opening_101
        dc.l    opening_102
        dc.l    opening_103
        dc.l    opening_104
        dc.l    opening_105
        dc.l    opening_106
        dc.l    opening_107
        dc.l    opening_108
        dc.l    opening_109
        dc.l    opening_110
        dc.l    opening_111
        dc.l    opening_112
        dc.l    opening_113
        dc.l    opening_114
        dc.l    opening_115
        dc.l    opening_116
        dc.l    opening_117
        dc.l    opening_118
        dc.l    opening_119
        dc.l    opening_120
        dc.l    opening_121
        dc.l    opening_122
        dc.l    opening_123
        dc.l    opening_124
        dc.l    opening_125
        dc.l    opening_126
        dc.l    opening_127
        dc.l    opening_128
        dc.l    opening_129
        dc.l    opening_130
        dc.l    opening_131
        dc.l    opening_132
        dc.l    opening_133
        dc.l    opening_134
        dc.l    opening_135
        dc.l    opening_136
        dc.l    opening_137
        dc.l    opening_138
        dc.l    opening_139
        dc.l    opening_140
        dc.l    opening_141
        dc.l    opening_142
        dc.l    opening_143
        dc.l    opening_144
        dc.l    opening_145
        dc.l    opening_146
        dc.l    opening_147
        dc.l    opening_148
        dc.l    opening_149
        dc.l    opening_150
        dc.l    opening_151
        dc.l    opening_152
        dc.l    opening_153
        dc.l    opening_154
        dc.l    opening_155
        dc.l    opening_156
        dc.l    opening_157
        dc.l    opening_158
        dc.l    opening_159
        dc.l    opening_160
        dc.l    opening_161
        dc.l    opening_162
        dc.l    opening_163
        dc.l    opening_164
        dc.l    opening_165
        dc.l    opening_166
        dc.l    opening_167
        dc.l    opening_168
        dc.l    opening_169
        dc.l    opening_170
        dc.l    opening_171
        dc.l    opening_172
        dc.l    opening_173
        dc.l    opening_174
        dc.l    opening_175
        dc.l    opening_176
        dc.l    opening_177
        dc.l    opening_178
        dc.l    opening_179
        dc.l    opening_180
        dc.l    opening_181
        dc.l    opening_182
        dc.l    opening_183
        dc.l    opening_184
        dc.l    opening_185
        dc.l    opening_186
        dc.l    opening_187
        dc.l    opening_188
        dc.l    opening_189
        dc.l    opening_190
        dc.l    opening_191
        dc.l    opening_192
        dc.l    opening_193
        dc.l    opening_194
        dc.l    opening_195
        dc.l    opening_196
        dc.l    opening_197
        dc.l    opening_198
        dc.l    opening_199
        dc.l    opening_200
        dc.l    opening_201
        dc.l    opening_202
        dc.l    opening_203
        dc.l    opening_204
        dc.l    opening_205
        dc.l    opening_206
        dc.l    opening_207
        dc.l    opening_208
        dc.l    opening_209
        dc.l    opening_210
        dc.l    opening_211
        dc.l    opening_212
        dc.l    opening_213
        dc.l    opening_214
        dc.l    opening_215
        dc.l    opening_216
        dc.l    opening_217
        dc.l    opening_218
        dc.l    opening_219
        dc.l    opening_220
        dc.l    opening_221
        dc.l    opening_222
        dc.l    opening_223
        dc.l    opening_224
        dc.l    opening_225
        dc.l    opening_226
        dc.l    opening_227
        dc.l    opening_228
        dc.l    opening_229
        dc.l    opening_230
        dc.l    opening_231
        dc.l    opening_232
        dc.l    opening_233
        dc.l    opening_234
        dc.l    opening_235
        dc.l    opening_236
        dc.l    opening_237
        dc.l    opening_238
        dc.l    opening_239
        dc.l    opening_240
        dc.l    opening_241
        dc.l    opening_242
        dc.l    opening_243
        dc.l    opening_244
        dc.l    opening_245
        dc.l    opening_246
        dc.l    opening_247
        dc.l    opening_248
        dc.l    opening_249
        dc.l    opening_250
        dc.l    opening_251
        dc.l    opening_252
        dc.l    opening_253
        dc.l    opening_254
        dc.l    opening_255
        dc.l    opening_256
        dc.l    opening_257
        dc.l    opening_258
        dc.l    opening_259
        dc.l    opening_260
        dc.l    opening_261
        dc.l    opening_262
        dc.l    opening_263
        dc.l    opening_264
        dc.l    opening_265
        dc.l    opening_266
        dc.l    opening_267
        dc.l    opening_268
        dc.l    opening_269
        dc.l    opening_270
        dc.l    opening_271
        dc.l    opening_272
        dc.l    opening_273
        dc.l    opening_274
        dc.l    opening_275
        dc.l    opening_276
        dc.l    opening_277
        dc.l    opening_278
        dc.l    opening_279
        dc.l    opening_280
        dc.l    opening_281
        dc.l    opening_282
        dc.l    opening_283
        dc.l    opening_284
        dc.l    opening_285
        dc.l    opening_286
        dc.l    opening_287
        dc.l    opening_288
        dc.l    opening_289
        dc.l    opening_290
        dc.l    opening_291
        dc.l    opening_292
        dc.l    opening_293
        dc.l    opening_294
        dc.l    opening_295
        dc.l    opening_296
        dc.l    opening_297
        dc.l    opening_298
        dc.l    opening_299
        dc.l    opening_300
        dc.l    opening_301
        dc.l    opening_302
        dc.l    opening_303
        dc.l    opening_304
        dc.l    opening_305
        dc.l    opening_306
        dc.l    opening_307
        dc.l    opening_308
        dc.l    opening_309
        dc.l    opening_310
        dc.l    opening_311
        dc.l    opening_312
        dc.l    opening_313
        dc.l    opening_314
        dc.l    opening_315
        dc.l    opening_316
        dc.l    opening_317
        dc.l    opening_318
        dc.l    opening_319
        dc.l    opening_320
        dc.l    opening_321
        dc.l    opening_322
        dc.l    opening_323
        dc.l    opening_324
        dc.l    opening_325
        dc.l    opening_326
        dc.l    opening_327
        dc.l    opening_328
        dc.l    opening_329
        dc.l    opening_330
        dc.l    opening_331
        dc.l    opening_332
        dc.l    opening_333
        dc.l    opening_334
        dc.l    opening_335
        dc.l    opening_336
        dc.l    opening_337
        dc.l    opening_338
        dc.l    opening_339
        dc.l    opening_340
        dc.l    opening_341
        dc.l    opening_342
        dc.l    opening_343
        dc.l    opening_344
        dc.l    opening_345
        dc.l    opening_346
        dc.l    opening_347
        dc.l    opening_348
        dc.l    opening_349
        dc.l    opening_350
        dc.l    opening_351
        dc.l    opening_352
        dc.l    opening_353
        dc.l    opening_354
        dc.l    opening_355
        dc.l    opening_356
        dc.l    opening_357
        dc.l    opening_358
        dc.l    opening_359
        dc.l    opening_360
        dc.l    opening_361
        dc.l    opening_362
        dc.l    opening_363
        dc.l    opening_364
        dc.l    opening_365
        dc.l    opening_366
        dc.l    opening_367
        dc.l    opening_368
        dc.l    opening_369
        dc.l    opening_370
        dc.l    opening_371
        dc.l    opening_372
        dc.l    opening_373
opening_1:
        dc.w    $0000
opening_2:
        dc.w    $724D,$0001,$13C0,$726D,$0001,$13C1,$728D,$0001,$13C2,$72AD,$0001,$13C3,$0000
opening_3:
        dc.w    $722D,$0001,$13C4,$724D,$0001,$13C5,$726D,$0001,$13C6,$728D,$0001,$13C7,$72AD,$0001,$13C8,$72CD
        dc.w    $0001,$13C9,$0000
opening_4:
        dc.w    $722D,$0001,$13CA,$724D,$0001,$13CB,$726D,$0001,$13CC,$728D,$0001,$13CD,$72AD,$0001,$13CE,$72CD
        dc.w    $0001,$13CF,$0000
opening_5:
        dc.w    $720D,$0001,$13D0,$722D,$0001,$13D1,$724D,$0001,$13D2,$726D,$0001,$13D3,$728D,$0001,$13D4,$72AD
        dc.w    $0001,$13D5,$72CD,$0001,$13D6,$72ED,$0001,$13D7,$0000
opening_6:
        dc.w    $720D,$0001,$13D8,$722D,$0001,$13D9,$724C,$0002,$13DA,$13DB,$726C,$0002,$13DC,$13DD,$728C,$0002
        dc.w    $13DE,$13DD,$72AC,$0002,$13DF,$13E0,$72CD,$0001,$13E1,$72ED,$0001,$13E2,$0000
opening_7:
        dc.w    $720D,$0001,$13E3,$722C,$0002,$13E4,$13E5,$724C,$0002,$13E6,$13DD,$726C,$0001,$13E7,$728C,$0001
        dc.w    $13E8,$72AC,$0002,$13E9,$13DD,$72CC,$0002,$13EA,$13EB,$72ED,$0001,$13EC,$0000
opening_8:
        dc.w    $720D,$0001,$13ED,$722C,$0002,$13EE,$13EF,$724C,$0001,$13F0,$726C,$0001,$13F1,$728C,$0001,$13F2
        dc.w    $72AC,$0001,$13F3,$72CC,$0002,$13F4,$13F5,$72ED,$0001,$13F6,$0000
opening_9:
        dc.w    $71ED,$0001,$13F7,$720D,$0001,$13F8,$722C,$0002,$13F9,$13DD,$724C,$0001,$13FA,$726C,$0001,$13FB
        dc.w    $728C,$0001,$13FC,$72AC,$0001,$13FD,$72CC,$0002,$13FE,$13DD,$72ED,$0001,$13FF,$730D,$0001,$1400
        dc.w    $0000
opening_10:
        dc.w    $71ED,$0001,$1401,$720C,$0002,$1402,$1403,$722C,$0001,$1404,$724C,$0001,$1405,$726B,$0002,$1406
        dc.w    $1407,$728B,$0002,$1408,$1409,$72AC,$0001,$140A,$72CC,$0001,$140B,$72EC,$0002,$140C,$140D,$730D
        dc.w    $0001,$140E,$0000
opening_11:
        dc.w    $71ED,$0001,$140F,$720C,$0002,$1410,$1411,$722C,$0001,$1412,$724B,$0002,$13C0,$1413,$726B,$0002
        dc.w    $13C1,$13DD,$728B,$0002,$13C2,$13DD,$72AB,$0002,$13C3,$1414,$72CC,$0001,$1415,$72EC,$0002,$1416
        dc.w    $1417,$730D,$0001,$1418,$0000
opening_12:
        dc.w    $71ED,$0001,$1419,$720C,$0002,$13E3,$141A,$722B,$0002,$13E4,$13E5,$724B,$0002,$13E6,$13DD,$726B
        dc.w    $0001,$13E7,$728B,$0001,$13E8,$72AB,$0002,$13E9,$13DD,$72CB,$0002,$13EA,$13EB,$72EC,$0002,$13EC
        dc.w    $141B,$730D,$0001,$141C,$0000
opening_13:
        dc.w    $71ED,$0001,$141D,$720C,$0002,$13ED,$13DD,$722B,$0002,$13EE,$13EF,$724B,$0001,$13F0,$726B,$0001
        dc.w    $13F1,$728B,$0001,$13F2,$72AB,$0001,$13F3,$72CB,$0002,$13F4,$13F5,$72EC,$0002,$13F6,$13DD,$730D
        dc.w    $0001,$141E,$0000
opening_14:
        dc.w    $71EC,$0002,$141F,$1420,$720C,$0001,$1421,$722B,$0002,$13CA,$1422,$724B,$0001,$13CB,$726B,$0001
        dc.w    $13CC,$728B,$0001,$13CD,$72AB,$0001,$13CE,$72CB,$0002,$13CF,$1423,$72EC,$0001,$1424,$730C,$0002
        dc.w    $1425,$1426,$0000
opening_15:
        dc.w    $71EC,$0002,$1427,$1428,$720B,$0002,$1429,$142A,$722B,$0002,$142B,$13DD,$724B,$0001,$142C,$726B
        dc.w    $0001,$142D,$728B,$0001,$142E,$72AB,$0001,$142F,$72CB,$0002,$1430,$13DD,$72EB,$0002,$1431,$1432
        dc.w    $730C,$0002,$1433,$1434,$0000
opening_16:
        dc.w    $71CD,$0001,$141F,$71EC,$0002,$1435,$1436,$720B,$0002,$1437,$1438,$722B,$0001,$1439,$724A,$0002
        dc.w    $141F,$143A,$726A,$0002,$143B,$13DD,$728A,$0002,$143C,$13DD,$72AA,$0002,$1425,$143D,$72CB,$0001
        dc.w    $143E,$72EB,$0002,$143F,$1440,$730C,$0002,$1441,$1442,$732D,$0001,$1425,$0000
opening_17:
        dc.w    $71CD,$0001,$1443,$71EC,$0002,$140F,$1444,$720B,$0002,$1410,$1411,$722B,$0001,$1412,$724A,$0002
        dc.w    $13C0,$1413,$726A,$0001,$13C1,$728A,$0001,$13C2,$72AA,$0002,$13C3,$1414,$72CB,$0001,$1415,$72EB
        dc.w    $0002,$1416,$1417,$730C,$0002,$1418,$1445,$732D,$0001,$1446,$0000
opening_18:
        dc.w    $71CD,$0001,$1447,$71EC,$0002,$1448,$1449,$720B,$0002,$144A,$144B,$722B,$0001,$144C,$724A,$0002
        dc.w    $144D,$13DD,$726A,$0001,$144E,$728A,$0001,$144F,$72AA,$0002,$1450,$13DD,$72CB,$0001,$1451,$72EB
        dc.w    $0002,$1452,$1453,$730C,$0002,$1454,$1455,$732D,$0001,$1456,$0000
opening_19:
        dc.w    $71CD,$0001,$1457,$71EC,$0002,$1458,$1459,$720B,$0002,$145A,$145B,$722A,$0002,$145C,$145D,$724A
        dc.w    $0001,$145E,$726A,$0001,$145F,$728A,$0001,$1460,$72AA,$0001,$1461,$72CA,$0002,$1462,$1463,$72EB
        dc.w    $0002,$1464,$1465,$730C,$0002,$1466,$1467,$732D,$0001,$1468,$0000
opening_20:
        dc.w    $71CD,$0001,$1469,$71EC,$0002,$146A,$146B,$720B,$0002,$146C,$13DD,$722A,$0002,$146D,$146E,$724A
        dc.w    $0001,$146F,$726A,$0001,$1470,$728A,$0001,$1471,$72AA,$0001,$1472,$72CA,$0002,$1473,$1474,$72EB
        dc.w    $0002,$1475,$13DD,$730C,$0002,$1476,$1477,$732D,$0001,$1478,$0000
opening_21:
        dc.w    $71CD,$0001,$1479,$71EB,$0203,$147A,$720B,$0001,$147D,$722A,$0002,$147E,$1407,$724A,$0001,$147F
        dc.w    $726A,$0001,$1480,$728A,$0001,$1481,$72AA,$0001,$1482,$72CA,$0002,$1483,$1409,$72EB,$0001,$1484
        dc.w    $730B,$0203,$1485,$732D,$0001,$1488,$0000
opening_22:
        dc.w    $71CD,$0001,$1489,$71EB,$0003,$1427,$1428,$1407,$720A,$0002,$1429,$142A,$722A,$0002,$142B,$13DD
        dc.w    $724A,$0001,$142C,$726A,$0001,$142D,$726E,$0002,$148A,$148B,$728A,$0001,$142E,$728E,$0002,$148C
        dc.w    $148D,$72AA,$0001,$142F,$72CA,$0002,$1430,$13DD,$72EA,$0002,$1431,$1432,$730B,$0003,$1433,$1434
        dc.w    $1409,$732D,$0001,$148E,$0000
opening_23:
        dc.w    $71CD,$0001,$148F,$71EB,$0003,$1401,$1490,$13DD,$720A,$0002,$1402,$1403,$722A,$0001,$1404,$724A
        dc.w    $0001,$1405,$7269,$0002,$1406,$1407,$726E,$0002,$1491,$1492,$7289,$0002,$1408,$1409,$728E,$0002
        dc.w    $1493,$1494,$72AA,$0001,$140A,$72CA,$0001,$140B,$72EA,$0002,$140C,$140D,$730B,$0003,$140E,$1495
        dc.w    $13DD,$732D,$0001,$1496,$0000
opening_24:
        dc.w    $71CC,$0002,$141F,$1497,$71EB,$0002,$1435,$1436,$720A,$0002,$1437,$1438,$722A,$0001,$1439,$7249
        dc.w    $0002,$141F,$143A,$724E,$0002,$1498,$1499,$7269,$0002,$143B,$13DD,$726E,$0002,$149A,$149B,$7289
        dc.w    $0002,$143C,$13DD,$728E,$0002,$149A,$149B,$72A9,$0002,$1425,$143D,$72AE,$0002,$149C,$149D,$72CA
        dc.w    $0001,$143E,$72EA,$0002,$143F,$1440,$730B,$0002,$1441,$1442,$732C,$0002,$1425,$149E,$0000
opening_25:
        dc.w    $71CC,$0002,$1443,$149F,$71EB,$0002,$140F,$1444,$720A,$0002,$1410,$1411,$722A,$0001,$1412,$7249
        dc.w    $0002,$13C0,$1413,$724E,$0002,$14A0,$14A1,$7269,$0001,$13C1,$7289,$0001,$13C2,$72A9,$0002,$13C3
        dc.w    $1414,$72AE,$0002,$14A2,$14A3,$72CA,$0001,$1415,$72EA,$0002,$1416,$1417,$730B,$0002,$1418,$1445
        dc.w    $732C,$0002,$1446,$14A4,$0000
opening_26:
        dc.w    $71CC,$0002,$1447,$14A5,$71EB,$0002,$1448,$1449,$720A,$0002,$144A,$144B,$722A,$0001,$144C,$7249
        dc.w    $0002,$144D,$13DD,$724E,$0002,$149A,$149B,$7269,$0001,$144E,$7289,$0001,$144F,$72A9,$0002,$1450
        dc.w    $13DD,$72AE,$0002,$149A,$149B,$72CA,$0001,$1451,$72EA,$0002,$1452,$1453,$730B,$0002,$1454,$1455
        dc.w    $732C,$0002,$1456,$14A6,$0000
opening_27:
        dc.w    $71CC,$0002,$14A7,$14A8,$71EB,$0002,$1419,$14A9,$720A,$0002,$13E3,$141A,$7229,$0002,$13E4,$13E5
        dc.w    $722E,$0002,$14AA,$14AB,$7249,$0001,$13E6,$7269,$0001,$13E7,$7289,$0001,$13E8,$72A9,$0001,$13E9
        dc.w    $72C9,$0002,$13EA,$13EB,$72CE,$0002,$14AC,$14AD,$72EA,$0002,$13EC,$141B,$730B,$0002,$141C,$14AE
        dc.w    $732C,$0002,$14AF,$14B0,$0000
opening_28:
        dc.w    $71CC,$0002,$1457,$14B1,$71EB,$0002,$1458,$1459,$720A,$0002,$145A,$145B,$7229,$0002,$145C,$145D
        dc.w    $722E,$0002,$14A0,$14A1,$7249,$0001,$145E,$7269,$0001,$145F,$7289,$0001,$1460,$72A9,$0001,$1461
        dc.w    $72C9,$0002,$1462,$1463,$72CE,$0002,$14A2,$14A3,$72EA,$0002,$1464,$1465,$730B,$0002,$1466,$1467
        dc.w    $732C,$0002,$1468,$14B2,$0000
opening_29:
        dc.w    $71CC,$0002,$14B3,$14B4,$71EB,$0002,$141D,$14B5,$720A,$0002,$13ED,$13DD,$7229,$0002,$13EE,$13EF
        dc.w    $722E,$0002,$149A,$149B,$7249,$0001,$13F0,$7269,$0001,$13F1,$7289,$0001,$13F2,$72A9,$0001,$13F3
        dc.w    $72C9,$0002,$13F4,$13F5,$72CE,$0002,$149A,$149B,$72EA,$0002,$13F6,$13DD,$730B,$0002,$141E,$14B6
        dc.w    $732C,$0002,$14B7,$14B8,$0000
opening_30:
        dc.w    $71CC,$0002,$1469,$14B9,$71EB,$0002,$146A,$146B,$720A,$0001,$146C,$720E,$0002,$1498,$1499,$7229
        dc.w    $0002,$146D,$146E,$7249,$0001,$146F,$7269,$0001,$1470,$7289,$0001,$1471,$72A9,$0001,$1472,$72C9
        dc.w    $0002,$1473,$1474,$72EA,$0001,$1475,$72EE,$0002,$149C,$149D,$730B,$0002,$1476,$1477,$732C,$0002
        dc.w    $1478,$14BA,$0000
opening_31:
        dc.w    $71CC,$0002,$1479,$14BB,$71EA,$0203,$147A,$720A,$0001,$147D,$720E,$0002,$148A,$148B,$7229,$0002
        dc.w    $147E,$1407,$7249,$0001,$147F,$7269,$0001,$1480,$7270,$0002,$14AA,$14BC,$7289,$0001,$1481,$7290
        dc.w    $0002,$14AC,$14BD,$72A9,$0001,$1482,$72C9,$0002,$1483,$1409,$72EA,$0001,$1484,$72EE,$0002,$148C
        dc.w    $148D,$730A,$0203,$1485,$732C,$0002,$1488,$14BE,$0000
opening_32:
        dc.w    $71CC,$0002,$14BF,$14C0,$71EA,$0003,$13F7,$14C1,$145B,$720A,$0001,$13F8,$720E,$0002,$14C2,$14C3
        dc.w    $7229,$0002,$13F9,$13DD,$7249,$0001,$13FA,$7269,$0001,$13FB,$7270,$0002,$14C2,$14C4,$7289,$0001
        dc.w    $13FC,$7290,$0002,$14C5,$14C6,$72A9,$0001,$13FD,$72C9,$0002,$13FE,$13DD,$72EA,$0001,$13FF,$72EE
        dc.w    $0002,$14C5,$14C7,$730A,$0003,$1400,$14C8,$1465,$732C,$0002,$14C9,$14CA,$0000
opening_33:
        dc.w    $71CC,$0002,$1489,$14CB,$71EA,$0003,$1427,$1428,$1407,$7209,$0002,$1429,$142A,$720E,$0002,$149A
        dc.w    $149B,$7229,$0001,$142B,$7249,$0001,$142C,$7250,$0002,$14CC,$14CD,$7269,$0001,$142D,$7270,$0002
        dc.w    $149A,$14CE,$7289,$0001,$142E,$7290,$0002,$149A,$14CE,$72A9,$0001,$142F,$72B0,$0002,$14CF,$14D0
        dc.w    $72C9,$0001,$1430,$72E9,$0002,$1431,$1432,$72EE,$0002,$149A,$149B,$730A,$0003,$1433,$1434,$1409
        dc.w    $732C,$0002,$148E,$14D1,$0000
opening_34:
        dc.w    $71CC,$0002,$14D2,$14D3,$71EA,$0003,$14D4,$14D5,$13DD,$71EE,$0002,$14CC,$14D6,$7209,$0002,$13D0
        dc.w    $14D7,$7229,$0001,$13D1,$7249,$0001,$13D2,$7250,$0002,$148A,$14D8,$7269,$0001,$13D3,$7289,$0001
        dc.w    $13D4,$72A9,$0001,$13D5,$72B0,$0002,$148C,$14D9,$72C9,$0001,$13D6,$72E9,$0002,$13D7,$14DA,$730A
        dc.w    $0003,$14DB,$14DC,$13DD,$730E,$0002,$14CF,$14DD,$732C,$0002,$14DE,$14DF,$0000
opening_35:
        dc.w    $71CC,$0002,$148F,$14E0,$71EA,$0002,$1401,$1490,$71EE,$0002,$14AA,$14AB,$7209,$0002,$1402,$1403
        dc.w    $7229,$0001,$1404,$7249,$0001,$1405,$7250,$0002,$14C2,$14C4,$7268,$0002,$1406,$1407,$7288,$0002
        dc.w    $1408,$1409,$72A9,$0001,$140A,$72B0,$0002,$14C5,$14C6,$72C9,$0001,$140B,$72E9,$0002,$140C,$140D
        dc.w    $730A,$0002,$140E,$1495,$730E,$0002,$14AC,$14AD,$732C,$0002,$1496,$14E1,$0000
opening_36:
        dc.w    $71CB,$0003,$141F,$1497,$14E2,$71EA,$0002,$1435,$1436,$71EE,$0002,$148A,$148B,$7209,$0002,$1437
        dc.w    $1438,$7229,$0001,$1439,$7248,$0002,$141F,$143A,$7250,$0002,$149A,$14CE,$7268,$0002,$143B,$13DD
        dc.w    $7288,$0002,$143C,$13DD,$72A8,$0002,$1425,$143D,$72B0,$0002,$149A,$14CE,$72C9,$0001,$143E,$72E9
        dc.w    $0002,$143F,$1440,$730A,$0002,$1441,$1442,$730E,$0002,$148C,$148D,$732B,$0003,$1425,$149E,$14E3
        dc.w    $0000
opening_37:
        dc.w    $71EE,$0002,$14A0,$14A1,$7230,$0002,$14AA,$14BC,$72D0,$0002,$14AC,$14BD,$730E,$0002,$14A2,$14A3
        dc.w    $0000
opening_38:
        dc.w    $71CB,$0003,$1429,$14E4,$14E5,$71EA,$0002,$14E6,$14E7,$71EE,$0002,$14C2,$14C3,$7209,$0002,$13D8
        dc.w    $14E8,$7229,$0001,$13D9,$7230,$0002,$14A0,$14E9,$7248,$0002,$13DA,$13DB,$7268,$0001,$13DC,$7288
        dc.w    $0001,$13DE,$72A8,$0002,$13DF,$13E0,$72C9,$0001,$13E1,$72D0,$0002,$14A2,$14EA,$72E9,$0002,$13E2
        dc.w    $14EB,$730A,$0002,$14EC,$14ED,$730E,$0002,$14C5,$14C7,$732B,$0003,$1431,$14EE,$14EF,$0000
opening_39:
        dc.w    $71CB,$0003,$1443,$149F,$14F0,$71EA,$0002,$140F,$1444,$71EE,$0002,$1491,$1492,$7209,$0002,$1410
        dc.w    $1411,$7229,$0001,$1412,$7230,$0002,$1491,$14F1,$7248,$0002,$13C0,$1413,$7268,$0001,$13C1,$7288
        dc.w    $0001,$13C2,$72A8,$0002,$13C3,$1414,$72C9,$0001,$1415,$72D0,$0002,$1493,$14F2,$72E9,$0002,$1416
        dc.w    $1417,$730A,$0002,$1418,$1445,$730E,$0002,$1493,$1494,$732B,$0003,$1446,$14A4,$14F3,$0000
opening_40:
        dc.w    $71CB,$0203,$14F4,$71EA,$0002,$14F7,$14F8,$71EE,$0002,$149A,$149B,$7209,$0002,$14F9,$14FA,$7229
        dc.w    $0001,$14FB,$7230,$0002,$149A,$14CE,$7248,$0002,$14FC,$14FD,$7268,$0001,$14FE,$7272,$0001,$14FF
        dc.w    $7288,$0001,$1500,$7292,$0001,$1501,$72A8,$0002,$1502,$1503,$72C9,$0001,$1504,$72D0,$0002,$149A
        dc.w    $14CE,$72E9,$0002,$1505,$1506,$730A,$0002,$1507,$1508,$730E,$0002,$149A,$149B,$732B,$0203,$1509
        dc.w    $0000
opening_41:
        dc.w    $71CE,$0002,$14CC,$14D6,$7210,$0002,$1498,$150C,$7272,$0001,$150D,$7292,$0001,$150E,$72F0,$0002
        dc.w    $149C,$150F,$732E,$0002,$14CF,$14DD,$0000
opening_42:
        dc.w    $71CB,$0005,$1447,$14A5,$1510,$1498,$1499,$71EA,$0002,$1448,$1449,$7209,$0002,$144A,$144B,$7210
        dc.w    $0002,$14AA,$14BC,$7229,$0001,$144C,$7248,$0002,$144D,$13DD,$7268,$0001,$144E,$7272,$0001,$1511
        dc.w    $7288,$0001,$144F,$7292,$0001,$1512,$72A8,$0002,$1450,$13DD,$72C9,$0001,$1451,$72E9,$0002,$1452
        dc.w    $1453,$72F0,$0002,$14AC,$14BD,$730A,$0002,$1454,$1455,$732B,$0005,$1456,$14A6,$1513,$149C,$149D
        dc.w    $0000
opening_43:
        dc.w    $7210,$0002,$14A0,$14E9,$7252,$0001,$1514,$7272,$0001,$1515,$7292,$0001,$1515,$72B2,$0001,$1516
        dc.w    $72F0,$0002,$14A2,$14EA,$0000
opening_44:
        dc.w    $71CB,$0005,$14A7,$14A8,$1517,$14AA,$14AB,$71EA,$0002,$1419,$14A9,$7209,$0002,$13E3,$141A,$7210
        dc.w    $0002,$14C2,$14C4,$7228,$0002,$13E4,$13E5,$7248,$0001,$13E6,$7252,$0001,$14FF,$7268,$0001,$13E7
        dc.w    $7288,$0001,$13E8,$72A8,$0001,$13E9,$72B2,$0001,$1501,$72C8,$0002,$13EA,$13EB,$72E9,$0002,$13EC
        dc.w    $141B,$72F0,$0002,$14C5,$14C6,$730A,$0002,$141C,$14AE,$732B,$0005,$14AF,$14B0,$1518,$14AC,$14AD
        dc.w    $0000
opening_45:
        dc.w    $7210,$0002,$1491,$14F1,$7252,$0001,$1519,$72B2,$0001,$151A,$72F0,$0002,$1493,$14F2,$0000
opening_46:
        dc.w    $71CB,$0203,$151B,$71CE,$0002,$148A,$148B,$71EA,$0002,$151E,$151F,$7209,$0002,$1520,$1521,$7210
        dc.w    $0002,$149A,$14CE,$7228,$0002,$13C4,$1522,$7248,$0001,$13C5,$7252,$0001,$1523,$7268,$0001,$13C6
        dc.w    $7288,$0001,$13C7,$72A8,$0001,$13C8,$72B2,$0001,$1524,$72C8,$0002,$13C9,$1525,$72E9,$0002,$1526
        dc.w    $1527,$72F0,$0002,$149A,$14CE,$730A,$0002,$1528,$1529,$732B,$0203,$152A,$732E,$0002,$148C,$148D
        dc.w    $0000
opening_47:
        dc.w    $71F0,$0002,$14CC,$14CD,$7252,$0001,$1511,$72B2,$0001,$1512,$7310,$0002,$14CF,$14D0,$0000
opening_48:
        dc.w    $71F0,$0002,$1498,$150C,$7232,$0001,$1514,$7252,$0001,$1515,$72B2,$0001,$1515,$72D2,$0001,$1516
        dc.w    $7310,$0002,$149C,$150F,$0000
opening_49:
        dc.w    $71CB,$0005,$1457,$14B1,$152D,$14A0,$14A1,$71EA,$0002,$1458,$1459,$71F0,$0002,$14AA,$14BC,$7209
        dc.w    $0002,$145A,$145B,$7228,$0002,$145C,$145D,$7232,$0001,$14FF,$7248,$0001,$145E,$7268,$0001,$145F
        dc.w    $7288,$0001,$1460,$72A8,$0001,$1461,$72C8,$0002,$1462,$1463,$72D2,$0001,$1501,$72E9,$0002,$1464
        dc.w    $1465,$730A,$0002,$1466,$1467,$7310,$0002,$14AC,$14BD,$732B,$0005,$1468,$14B2,$152E,$14A2,$14A3
        dc.w    $0000
opening_50:
        dc.w    $71F0,$0002,$148A,$14D8,$7232,$0001,$152F,$72D2,$0001,$1530,$7310,$0002,$148C,$14D9,$0000
opening_51:
        dc.w    $7232,$0001,$1519,$72D2,$0001,$151A,$0000
opening_52:
        dc.w    $71F0,$0002,$14A0,$14E9,$7232,$0001,$150D,$72D2,$0001,$150E,$7310,$0002,$14A2,$14EA,$0000
opening_53:
        dc.w    $7232,$0001,$1523,$72D2,$0001,$1524,$0000
opening_54:
        dc.w    $71CB,$0003,$14B3,$14B4,$1531,$71EA,$0002,$141D,$14B5,$71F0,$0002,$14C2,$14C4,$7209,$0002,$13ED
        dc.w    $13DD,$7228,$0002,$13EE,$13EF,$7232,$0001,$1511,$7248,$0001,$13F0,$7268,$0001,$13F1,$7288,$0001
        dc.w    $13F2,$72A8,$0001,$13F3,$72C8,$0002,$13F4,$13F5,$72D2,$0001,$1512,$72E9,$0002,$13F6,$13DD,$730A
        dc.w    $0002,$141E,$14B6,$7310,$0002,$14C5,$14C6,$732B,$0003,$14B7,$14B8,$1532,$0000
opening_55:
        dc.w    $7232,$0001,$1515,$72D2,$0001,$1515,$0000
opening_56:
        dc.w    $7212,$0001,$1514,$72F2,$0001,$1516,$0000
opening_57:
        dc.w    $71F0,$0002,$1491,$14F1,$7212,$0001,$14FF,$72F2,$0001,$1501,$7310,$0002,$1493,$14F2,$0000
opening_58:
        dc.w    $7212,$0001,$152F,$72F2,$0001,$1530,$0000
opening_59:
        dc.w    $71F0,$0002,$14C2,$14C4,$7310,$0002,$14C5,$14C6,$0000
opening_60:
        dc.w    $7212,$0001,$1519,$72F2,$0001,$151A,$0000
opening_61:
        dc.w    $71CE,$0002,$148A,$148B,$732E,$0002,$148C,$148D,$0000
opening_62:
        dc.w    $7212,$0001,$150D,$72F2,$0001,$150E,$0000
opening_63:
        dc.w    $7212,$0001,$1519,$72F2,$0001,$151A,$0000
opening_64:
        dc.w    $71CE,$0002,$14AA,$14AB,$732E,$0002,$14AC,$14AD,$0000
opening_65:
        dc.w    $71F0,$0002,$1491,$14F1,$7212,$0001,$152F,$72F2,$0001,$1530,$7310,$0002,$1493,$14F2,$0000
opening_66:
        dc.w    $7212,$0001,$14FF,$72F2,$0001,$1501,$0000
opening_67:
        dc.w    $71CE,$0002,$148A,$148B,$732E,$0002,$148C,$148D,$0000
opening_68:
        dc.w    $7212,$0001,$1514,$72F2,$0001,$1516,$0000
opening_69:
        dc.w    $71CB,$0203,$1533,$71CE,$0002,$14AA,$14AB,$71EA,$0002,$1536,$1537,$71F0,$0002,$14C2,$14C4,$7209
        dc.w    $0002,$1538,$1539,$7212,$0001,$0020,$7228,$0002,$145C,$153A,$7232,$0001,$1511,$7248,$0001,$153B
        dc.w    $7268,$0001,$153C,$7288,$0001,$153D,$72A8,$0001,$153E,$72C8,$0002,$153F,$1540,$72E9,$0001,$1541
        dc.w    $7309,$0003,$1425,$1542,$1543,$7310,$0002,$149A,$14CE,$732B,$0203,$1544,$732E,$0002,$14A2,$14A3
        dc.w    $0000
opening_70:
        dc.w    $71F0,$0002,$14A0,$14E9,$7310,$0002,$1493,$14F2,$0000
opening_71:
        dc.w    $71CB,$0003,$0020,$1547,$1548,$71EA,$0002,$1549,$154A,$71F0,$0002,$148A,$14D8,$7209,$0002,$154B
        dc.w    $154C,$7228,$0002,$154D,$154E,$7232,$0001,$1523,$7248,$0001,$154F,$7268,$0001,$1550,$7288,$0001
        dc.w    $1551,$72A8,$0001,$1552,$72C8,$0002,$1553,$1465,$72E9,$0001,$1554,$72F2,$0001,$1501,$7309,$0003
        dc.w    $1400,$1555,$13DD,$7310,$0002,$149A,$14CE,$732B,$0203,$1556,$732E,$0002,$1493,$1494,$0000
opening_72:
        dc.w    $71CC,$0004,$1559,$155A,$1498,$1499,$71EA,$0203,$155B,$71F0,$0002,$14AA,$14BC,$7209,$0002,$155E
        dc.w    $155F,$7228,$0002,$1560,$1561,$7232,$0001,$150D,$7248,$0001,$1562,$7268,$0001,$1563,$7288,$0001
        dc.w    $1564,$72A8,$0001,$1565,$72C8,$0002,$1566,$13DD,$72E9,$0001,$1567,$72F2,$0001,$1530,$7309,$0002
        dc.w    $14DB,$1568,$732A,$0204,$1569,$732E,$0004,$149A,$149B,$14CF,$14D0,$0000
opening_73:
        dc.w    $71CC,$0104,$0020,$71EA,$0204,$156D,$71F0,$0002,$14CC,$14CD,$7209,$0002,$14D4,$1571,$7228,$0002
        dc.w    $0020,$1572,$7232,$0001,$152F,$7248,$0001,$1573,$7268,$0001,$1574,$7288,$0001,$1575,$72A8,$0001
        dc.w    $1576,$72C8,$0001,$1577,$72E8,$0002,$1578,$1579,$72F2,$0001,$150E,$7309,$0002,$157A,$157B,$732A
        dc.w    $0203,$157C,$732D,$0001,$13DD,$7330,$0002,$14AC,$14BD,$734C,$0004,$157F,$1580,$149C,$149D,$0000
opening_74:
        dc.w    $71EA,$0001,$0020,$71EB,$0203,$1581,$71EE,$0004,$1491,$1492,$0020,$0020,$7209,$0002,$13F7,$1584
        dc.w    $7229,$0001,$1585,$7232,$0001,$14FF,$7248,$0002,$1586,$145B,$7268,$0001,$1587,$7288,$0001,$1588
        dc.w    $72A8,$0001,$1589,$72C8,$0001,$158A,$72E8,$0002,$158B,$158C,$72F2,$0001,$1524,$7309,$0002,$158D
        dc.w    $158E,$732A,$0003,$158F,$1590,$13DD,$7330,$0002,$148C,$14D9,$734C,$0004,$1591,$1592,$14AC,$14AD
        dc.w    $0000
opening_75:
        dc.w    $71EB,$0005,$14B3,$14B4,$1531,$14A0,$14A1,$7209,$0003,$0020,$141D,$14B5,$7210,$0002,$14A0,$14E9
        dc.w    $7229,$0001,$13ED,$7232,$0001,$0020,$7248,$0002,$13EE,$13EF,$7268,$0001,$13F0,$7288,$0001,$13F1
        dc.w    $72A8,$0001,$13F2,$72C8,$0001,$13F3,$72E8,$0002,$13F4,$13F5,$72F2,$0001,$1515,$7309,$0002,$13F6
        dc.w    $13DD,$732A,$0002,$141E,$14B6,$7330,$0002,$14A2,$14EA,$734B,$0005,$14B7,$14B8,$1532,$14A2,$14A3
        dc.w    $0000
opening_76:
        dc.w    $71EB,$0005,$0020,$1547,$1548,$14AA,$14AB,$720A,$0002,$1549,$154A,$7210,$0002,$14AA,$14BC,$7229
        dc.w    $0002,$154B,$154C,$7248,$0002,$154D,$154E,$7252,$0001,$1511,$7268,$0001,$154F,$7288,$0001,$1550
        dc.w    $72A8,$0001,$1551,$72C8,$0001,$1552,$72E8,$0002,$1553,$1465,$7309,$0001,$1554,$7312,$0001,$1530
        dc.w    $7329,$0003,$1400,$1555,$13DD,$7330,$0002,$1493,$14F2,$734B,$0203,$1556,$734E,$0002,$1493,$1494
        dc.w    $0000
opening_77:
        dc.w    $71EC,$0004,$141F,$1593,$14CC,$14D6,$720A,$0203,$1594,$7210,$0002,$14CC,$14CD,$7229,$0002,$1597
        dc.w    $1598,$7248,$0002,$141F,$1599,$7252,$0001,$150D,$7268,$0001,$159A,$7288,$0001,$159B,$72A8,$0001
        dc.w    $159C,$72C8,$0001,$159D,$72E8,$0002,$159E,$13DD,$7308,$0002,$1425,$159F,$7312,$0001,$150E,$7329
        dc.w    $0002,$15A0,$15A1,$7330,$0002,$149A,$14CE,$734A,$0203,$15A2,$734D,$0005,$13DD,$149A,$149B,$14CF
        dc.w    $14D0,$736C,$0004,$1425,$15A5,$14CF,$14DD,$0000
opening_78:
        dc.w    $71EC,$0104,$0020,$720A,$0001,$0020,$720B,$0203,$1581,$720E,$0004,$1491,$1492,$0020,$0020,$7229
        dc.w    $0002,$13F7,$1584,$7230,$0002,$1491,$14F1,$7248,$0002,$0020,$1585,$7252,$0001,$152F,$7268,$0002
        dc.w    $1586,$145B,$7288,$0001,$1587,$72A8,$0001,$1588,$72C8,$0001,$1589,$72E8,$0001,$158A,$7308,$0002
        dc.w    $158B,$158C,$7312,$0001,$1512,$7329,$0002,$158D,$158E,$734A,$0003,$158F,$1590,$13DD,$7350,$0002
        dc.w    $14AC,$14BD,$736C,$0004,$1591,$1592,$14AC,$14AD,$0000
opening_79:
        dc.w    $720B,$0005,$14B3,$14B4,$1531,$14A0,$14A1,$7229,$0003,$0020,$141D,$14B5,$7230,$0002,$148A,$14D8
        dc.w    $7249,$0001,$13ED,$7252,$0001,$1514,$7268,$0002,$13EE,$13EF,$7288,$0001,$13F0,$72A8,$0001,$13F1
        dc.w    $72C8,$0001,$13F2,$72E8,$0001,$13F3,$7308,$0002,$13F4,$13F5,$7312,$0001,$1515,$7329,$0002,$13F6
        dc.w    $13DD,$7332,$0001,$1516,$734A,$0002,$141E,$14B6,$7350,$0002,$148C,$14D9,$736B,$0005,$14B7,$14B8
        dc.w    $1532,$14A2,$14A3,$0000
opening_80:
        dc.w    $720B,$0005,$0020,$1547,$1548,$14AA,$14AB,$722A,$0002,$1549,$154A,$7230,$0002,$1498,$150C,$7249
        dc.w    $0002,$154B,$154C,$7252,$0001,$0020,$7268,$0002,$154D,$154E,$7288,$0001,$154F,$72A8,$0001,$1550
        dc.w    $72C8,$0001,$1551,$72E8,$0001,$1552,$7308,$0002,$1553,$1465,$7329,$0001,$1554,$7332,$0001,$151A
        dc.w    $7349,$0003,$1400,$1555,$13DD,$7350,$0002,$14C5,$14C6,$736B,$0203,$1556,$736E,$0002,$1493,$1494
        dc.w    $0000
opening_81:
        dc.w    $720C,$0104,$0020,$722A,$0204,$156D,$7230,$0002,$0020,$0020,$7249,$0002,$14D4,$1571,$7250,$0002
        dc.w    $1491,$14F1,$7268,$0002,$0020,$1572,$7272,$0001,$150D,$7288,$0001,$1573,$72A8,$0001,$1574,$72C8
        dc.w    $0001,$1575,$72E8,$0001,$1576,$7308,$0002,$1577,$13DD,$7328,$0002,$1578,$1579,$7332,$0001,$1512
        dc.w    $7349,$0002,$157A,$157B,$7350,$0002,$149A,$14CE,$736A,$0203,$157C,$736D,$0005,$13DD,$149A,$149B
        dc.w    $14CF,$14D0,$738C,$0004,$157F,$1580,$149C,$149D,$0000
opening_82:
        dc.w    $722A,$0001,$0020,$722B,$0203,$15A6,$722E,$0002,$14C2,$14C3,$7249,$0003,$141F,$15A9,$15AA,$7250
        dc.w    $0002,$14A0,$14E9,$7269,$0001,$15AB,$7272,$0001,$152F,$7288,$0002,$15AC,$15AD,$72A8,$0001,$15AE
        dc.w    $72C8,$0001,$15AF,$72E8,$0001,$15B0,$7308,$0001,$15B1,$7328,$0002,$1462,$15B2,$7332,$0001,$1515
        dc.w    $7349,$0002,$15B3,$15B4,$7352,$0001,$1516,$736A,$0003,$15B5,$15B6,$13DD,$7370,$0002,$14AC,$14BD
        dc.w    $738B,$0203,$15B7,$738E,$0002,$148C,$148D,$0000
opening_83:
        dc.w    $7208,$0002,$25BA,$25BB,$722B,$0005,$0020,$1547,$1548,$14AA,$14AB,$7249,$0003,$0020,$1549,$154A
        dc.w    $7250,$0002,$1498,$150C,$7269,$0002,$154B,$154C,$7272,$0001,$1514,$7288,$0002,$154D,$154E,$72A8
        dc.w    $0001,$154F,$72C8,$0001,$1550,$72E8,$0001,$1551,$7308,$0001,$1552,$7328,$0002,$1553,$1465,$7349
        dc.w    $0002,$1554,$13DD,$7352,$0001,$150E,$7369,$0003,$1400,$1555,$13DD,$7370,$0002,$14C5,$14C6,$738B
        dc.w    $0203,$1556,$738E,$0002,$1493,$1494,$0000
opening_84:
        dc.w    $7208,$0002,$25BC,$25BD,$720D,$0002,$25BE,$25BF,$722C,$0004,$141F,$1593,$14CC,$14D6,$724A,$0203
        dc.w    $1594,$7250,$0002,$0020,$0020,$7269,$0002,$1597,$1598,$7272,$0001,$0020,$7288,$0002,$141F,$1599
        dc.w    $7292,$0001,$1511,$72A8,$0001,$159A,$72C8,$0001,$159B,$72E8,$0001,$159C,$7308,$0001,$159D,$7328
        dc.w    $0002,$159E,$13DD,$7348,$0002,$1425,$159F,$7352,$0001,$1512,$7369,$0002,$15A0,$15A1,$7370,$0002
        dc.w    $149A,$14CE,$738A,$0203,$15A2,$738D,$0003,$13DD,$149A,$149B,$73AC,$0004,$1425,$15A5,$14CF,$14DD
        dc.w    $0000
opening_85:
        dc.w    $7208,$0002,$25C0,$25C1,$720D,$0002,$25C2,$25C3,$7228,$0002,$25C4,$25C5,$722C,$0004,$0020,$25C6
        dc.w    $25C7,$0020,$724A,$0001,$0020,$724B,$0203,$15A6,$724E,$0002,$14C2,$14C3,$7269,$0003,$141F,$15A9
        dc.w    $15AA,$7270,$0002,$14A0,$14E9,$7288,$0002,$0020,$15AB,$7292,$0001,$1519,$72A8,$0002,$15AC,$15AD
        dc.w    $72C8,$0001,$15AE,$72E8,$0001,$15AF,$7308,$0001,$15B0,$7328,$0001,$15B1,$7348,$0002,$1462,$15B2
        dc.w    $7352,$0001,$1515,$7369,$0002,$15B3,$15B4,$7372,$0001,$1501,$738A,$0003,$15B5,$15B6,$13DD,$7390
        dc.w    $0002,$14AC,$14BD,$73AB,$0203,$15B7,$73AE,$0002,$148C,$148D,$0000
opening_86:
        dc.w    $720D,$0002,$25C8,$25C9,$7228,$0002,$25CA,$25CB,$722D,$0002,$25CC,$25CD,$7231,$0002,$25CE,$25CF
        dc.w    $724B,$0005,$0020,$1547,$1548,$1498,$1499,$7269,$0003,$0020,$1549,$154A,$7270,$0002,$1498,$150C
        dc.w    $7289,$0002,$154B,$154C,$7292,$0001,$14FF,$72A8,$0002,$154D,$154E,$72C8,$0001,$154F,$72E8,$0001
        dc.w    $1550,$7308,$0001,$1551,$7328,$0001,$1552,$7348,$0002,$1553,$1465,$7369,$0002,$1554,$13DD,$7372
        dc.w    $0001,$1524,$7389,$0003,$1400,$1555,$13DD,$7390,$0002,$14C5,$14C6,$73AB,$0203,$1556,$73AE,$0002
        dc.w    $14C5,$14C7,$0000
opening_87:
        dc.w    $7228,$0002,$25D0,$25D1,$722D,$0002,$25D2,$25D3,$7231,$0002,$25D4,$25D5,$724C,$0004,$141F,$1593
        dc.w    $0020,$0020,$726A,$0203,$1594,$7270,$0002,$0020,$0020,$7289,$0002,$1597,$1598,$7292,$0001,$0020
        dc.w    $72A8,$0002,$141F,$1599,$72C8,$0001,$159A,$72E8,$0001,$159B,$7308,$0001,$159C,$7328,$0001,$159D
        dc.w    $7348,$0002,$159E,$13DD,$7368,$0002,$1425,$159F,$7372,$0001,$1515,$7389,$0002,$15A0,$15A1,$7390
        dc.w    $0002,$149A,$14CE,$73AA,$0203,$15A2,$73AD,$0003,$13DD,$149A,$149B,$73CC,$0002,$1425,$15A5,$0000
opening_88:
        dc.w    $7228,$0002,$25D6,$23DD,$722D,$0002,$25D7,$25D8,$7231,$0002,$25D9,$25DA,$7248,$0002,$25C4,$25C5
        dc.w    $724C,$0003,$0020,$25C6,$25C7,$7251,$0002,$25DB,$25DC,$726A,$0001,$0020,$726B,$0203,$15A6,$726E
        dc.w    $0002,$14A0,$14A1,$7289,$0003,$141F,$15A9,$15AA,$7290,$0002,$14A0,$14E9,$72A8,$0002,$0020,$15AB
        dc.w    $72B2,$0001,$150D,$72C8,$0002,$15AC,$15AD,$72E8,$0001,$15AE,$7308,$0001,$15AF,$7328,$0001,$15B0
        dc.w    $7348,$0001,$15B1,$7368,$0002,$1462,$15B2,$7389,$0002,$15B3,$15B4,$7392,$0001,$1530,$73AA,$0003
        dc.w    $15B5,$15B6,$13DD,$73B0,$0002,$14AC,$14BD,$73CB,$0203,$15B7,$73CE,$0002,$14AC,$14AD,$0000
opening_89:
        dc.w    $7248,$0002,$25DD,$25DE,$724D,$0002,$25DF,$25E0,$7251,$0002,$25E1,$25E2,$726B,$0203,$1533,$726E
        dc.w    $0002,$14AA,$14AB,$7289,$0003,$0020,$1536,$1537,$7290,$0002,$14AA,$14BC,$72A9,$0002,$1538,$1539
        dc.w    $72B2,$0001,$152F,$72C8,$0002,$145C,$153A,$72E8,$0001,$153B,$7308,$0001,$153C,$7328,$0001,$153D
        dc.w    $7348,$0001,$153E,$7368,$0002,$153F,$1540,$7389,$0002,$1541,$13DD,$7392,$0001,$150E,$73A9,$0003
        dc.w    $1425,$1542,$1543,$73B0,$0002,$14A2,$14EA,$73CB,$0203,$1544,$73CE,$0002,$14A2,$14A3,$0000
opening_90:
        dc.w    $7208,$0002,$25E3,$25E4,$7248,$0002,$25D0,$25D1,$724D,$0002,$25D2,$25D3,$7251,$0002,$25E5,$25E6
        dc.w    $726B,$0005,$0020,$141F,$1593,$0020,$0020,$728A,$0203,$1594,$7290,$0002,$0020,$0020,$72A9,$0002
        dc.w    $1597,$1598,$72B2,$0001,$1514,$72C8,$0002,$141F,$1599,$72E8,$0001,$159A,$7308,$0001,$159B,$7328
        dc.w    $0001,$159C,$7348,$0001,$159D,$7368,$0002,$159E,$13DD,$7388,$0002,$1425,$159F,$7392,$0001,$1515
        dc.w    $73A9,$0003,$15A0,$15A1,$13DD,$73B0,$0003,$149A,$14CE,$1516,$73CA,$0203,$15A2,$73CD,$0003,$13DD
        dc.w    $149A,$149B,$73EC,$0002,$1425,$15A5,$0000
opening_91:
        dc.w    $720D,$0002,$25C2,$25C3,$7231,$0002,$25E7,$25E8,$7248,$0002,$25D6,$23DD,$724D,$0002,$25D7,$25D8
        dc.w    $7251,$0002,$25E9,$25EA,$726C,$0002,$0020,$0020,$728A,$0001,$0020,$728B,$0203,$1581,$728E,$0002
        dc.w    $14C2,$14C3,$72A9,$0002,$13F7,$1584,$72B0,$0003,$14C2,$14C4,$0020,$72C8,$0002,$0020,$1585,$72D2
        dc.w    $0001,$1511,$72E8,$0002,$1586,$145B,$7308,$0001,$1587,$7328,$0001,$1588,$7348,$0001,$1589,$7368
        dc.w    $0001,$158A,$7388,$0002,$158B,$158C,$73A9,$0002,$158D,$158E,$73B2,$0001,$1530,$73CA,$0003,$158F
        dc.w    $1590,$13DD,$73D0,$0002,$149C,$150F,$73EC,$0004,$1591,$1592,$149C,$149D,$0000
opening_92:
        dc.w    $720D,$0002,$25EB,$25EC,$7231,$0002,$25ED,$25EE,$7268,$0002,$25EF,$25F0,$726D,$0002,$25F1,$25F2
        dc.w    $7271,$0002,$25F3,$25F4,$728B,$0005,$14B3,$14B4,$1531,$148A,$148B,$72A9,$0003,$0020,$141D,$14B5
        dc.w    $72B0,$0002,$14A0,$14E9,$72C9,$0001,$13ED,$72D2,$0001,$150D,$72E8,$0002,$13EE,$13EF,$7308,$0001
        dc.w    $13F0,$7328,$0001,$13F1,$7348,$0001,$13F2,$7368,$0001,$13F3,$7388,$0002,$13F4,$13F5,$73A9,$0002
        dc.w    $13F6,$13DD,$73B2,$0001,$150E,$73CA,$0002,$141E,$14B6,$73D0,$0002,$14A2,$14EA,$73EB,$0005,$14B7
        dc.w    $14B8,$1532,$148C,$148D,$0000
opening_93:
        dc.w    $7208,$0002,$25F5,$25F6,$720D,$0002,$25F7,$25F8,$7231,$0002,$25E9,$25EA,$7268,$0002,$25CA,$25CB
        dc.w    $726D,$0002,$25CC,$25CD,$7271,$0002,$25F9,$25FA,$728B,$0005,$0020,$1547,$1548,$1498,$1499,$72AA
        dc.w    $0002,$1549,$154A,$72B0,$0002,$14AA,$14BC,$72C9,$0002,$154B,$154C,$72D2,$0001,$152F,$72E8,$0002
        dc.w    $154D,$154E,$7308,$0001,$154F,$7328,$0001,$1550,$7348,$0001,$1551,$7368,$0001,$1552,$7388,$0002
        dc.w    $1553,$1465,$73A9,$0001,$1554,$73B2,$0001,$1512,$73C9,$0003,$1400,$1555,$13DD,$73D0,$0002,$1493
        dc.w    $14F2,$73EB,$0203,$1556,$73EE,$0002,$14C5,$14C7,$0000
opening_94:
        dc.w    $7211,$0002,$25FB,$25FC,$7268,$0002,$25D0,$25D1,$726D,$0002,$25D2,$25D3,$7271,$0002,$25E5,$25E6
        dc.w    $728C,$0004,$141F,$1593,$0020,$0020,$72AA,$0203,$1594,$72B0,$0002,$14CC,$14CD,$72C9,$0002,$1597
        dc.w    $1598,$72D2,$0001,$1514,$72E8,$0002,$141F,$1599,$7308,$0001,$159A,$7328,$0001,$159B,$7348,$0001
        dc.w    $159C,$7368,$0001,$159D,$7388,$0002,$159E,$13DD,$73A8,$0002,$1425,$159F,$73B2,$0001,$1515,$73C9
        dc.w    $0002,$15A0,$15A1,$73D0,$0003,$149A,$14CE,$1516,$73EA,$0203,$15A2,$73ED,$0005,$13DD,$149A,$149B
        dc.w    $14CF,$14D0,$740C,$0002,$1425,$15A5,$0000
opening_95:
        dc.w    $7208,$0002,$25FD,$25FE,$720D,$0002,$25FF,$2600,$7211,$0002,$2601,$2602,$7268,$0002,$25D6,$23DD
        dc.w    $726D,$0002,$25D7,$25D8,$7271,$0002,$25E9,$25EA,$728C,$0002,$0020,$0020,$72AA,$0001,$0020,$72AB
        dc.w    $0203,$1581,$72AE,$0004,$14C2,$14C3,$0020,$0020,$72C9,$0002,$13F7,$1584,$72D0,$0003,$1491,$14F1
        dc.w    $0020,$72E8,$0002,$0020,$1585,$72F2,$0001,$1511,$7308,$0002,$1586,$145B,$7328,$0001,$1587,$7348
        dc.w    $0001,$1588,$7368,$0001,$1589,$7388,$0001,$158A,$73A8,$0002,$158B,$158C,$73C9,$0002,$158D,$158E
        dc.w    $73D2,$0001,$1530,$73EA,$0003,$158F,$1590,$13DD,$73F0,$0002,$14AC,$14BD,$740C,$0004,$1591,$1592
        dc.w    $149C,$149D,$0000
opening_96:
        dc.w    $7208,$0002,$25D6,$2603,$720D,$0002,$2604,$2605,$7211,$0002,$2606,$2607,$7288,$0002,$25EF,$25F0
        dc.w    $728D,$0002,$25F1,$25F2,$7291,$0002,$25F3,$25F4,$72AB,$0005,$14B3,$14B4,$1531,$148A,$148B,$72C9
        dc.w    $0003,$0020,$141D,$14B5,$72D0,$0002,$14C2,$14C4,$72E9,$0001,$13ED,$72F2,$0001,$150D,$7308,$0002
        dc.w    $13EE,$13EF,$7328,$0001,$13F0,$7348,$0001,$13F1,$7368,$0001,$13F2,$7388,$0001,$13F3,$73A8,$0002
        dc.w    $13F4,$13F5,$73C9,$0002,$13F6,$13DD,$73D2,$0001,$150E,$73EA,$0002,$141E,$14B6,$73F0,$0002,$14C5
        dc.w    $14C6,$740B,$0005,$14B7,$14B8,$1532,$148C,$148D,$0000
opening_97:
        dc.w    $7209,$0001,$2608,$7211,$0002,$2609,$260A,$7288,$0002,$25DD,$25DE,$728D,$0002,$25DF,$25E0,$7291
        dc.w    $0002,$25E1,$25E2,$72AB,$0203,$1533,$72AE,$0002,$14AA,$14AB,$72CA,$0002,$1536,$1537,$72D0,$0002
        dc.w    $14A0,$14E9,$72E9,$0002,$1538,$1539,$72F2,$0001,$1519,$7308,$0002,$145C,$153A,$7328,$0001,$153B
        dc.w    $7348,$0001,$153C,$7368,$0001,$153D,$7388,$0001,$153E,$73A8,$0002,$153F,$1540,$73C9,$0001,$1541
        dc.w    $73D2,$0001,$1524,$73E9,$0003,$1425,$1542,$1543,$73F0,$0002,$1493,$14F2,$740B,$0203,$1544,$740E
        dc.w    $0002,$14A2,$14A3,$0000
opening_98:
        dc.w    $7209,$0002,$23DD,$25EA,$720D,$0002,$260B,$260C,$722A,$0001,$25F4,$7288,$0002,$260D,$260E,$728D
        dc.w    $0002,$260F,$2610,$7291,$0002,$2611,$2612,$72AB,$0005,$0020,$1559,$155A,$14CC,$14D6,$72CA,$0203
        dc.w    $155B,$72D0,$0002,$14AA,$14BC,$72E9,$0002,$155E,$155F,$72F2,$0001,$14FF,$7308,$0002,$1560,$1561
        dc.w    $7328,$0001,$1562,$7348,$0001,$1563,$7368,$0001,$1564,$7388,$0001,$1565,$73A8,$0002,$1566,$13DD
        dc.w    $73C9,$0001,$1567,$73D2,$0001,$1515,$73E9,$0003,$14DB,$1568,$13DD,$73F0,$0002,$149A,$14CE,$740A
        dc.w    $0204,$1569,$740E,$0004,$1493,$1494,$14CF,$14D0,$0000
opening_99:
        dc.w    $720A,$0002,$23DD,$2613,$7211,$0002,$25D9,$25DA,$722A,$0002,$25F0,$2614,$7288,$0002,$25D0,$25D1
        dc.w    $728D,$0002,$25D2,$25D3,$7291,$0002,$25E5,$25E6,$72AC,$0004,$141F,$1593,$0020,$0020,$72CA,$0203
        dc.w    $1594,$72D0,$0002,$1498,$150C,$72E9,$0002,$1597,$1598,$72F2,$0001,$1514,$7308,$0002,$141F,$1599
        dc.w    $7328,$0001,$159A,$7348,$0001,$159B,$7368,$0001,$159C,$7388,$0001,$159D,$73A8,$0001,$159E,$73C8
        dc.w    $0002,$1425,$159F,$73E9,$0002,$15A0,$15A1,$73F2,$0001,$1516,$740A,$0203,$15A2,$740D,$0001,$13DD
        dc.w    $740E,$0203,$149A,$7411,$0001,$150F,$742C,$0002,$1425,$15A5,$0000
opening_100:
        dc.w    $720B,$0002,$23DD,$2613,$7211,$0002,$25E7,$25E8,$722B,$0002,$25F0,$2614,$7288,$0002,$2615,$2616
        dc.w    $728D,$0002,$2617,$2618,$7291,$0002,$2619,$261A,$72AC,$0002,$0020,$0020,$72CA,$0204,$156D,$72CE
        dc.w    $0004,$1491,$1492,$14CC,$14CD,$72E9,$0002,$14D4,$1571,$72F2,$0001,$0020,$7308,$0002,$0020,$1572
        dc.w    $7328,$0001,$1573,$7348,$0001,$1574,$7368,$0001,$1575,$7388,$0001,$1576,$73A8,$0001,$1577,$73C8
        dc.w    $0002,$1578,$1579,$73E9,$0002,$157A,$157B,$73F2,$0001,$1501,$740A,$0203,$157C,$7410,$0002,$14AC
        dc.w    $14BD,$742C,$0004,$157F,$1580,$14CF,$14DD,$0000
opening_101:
        dc.w    $720C,$0003,$23DD,$23DD,$25D8,$7211,$0002,$25ED,$25EE,$722C,$0002,$25F0,$261B,$72D0,$0002,$1498
        dc.w    $150C,$7312,$0001,$1511,$73F2,$0001,$1516,$7410,$0002,$148C,$14D9,$0000
opening_102:
        dc.w    $720E,$0001,$261C,$722E,$0001,$261D,$7288,$0002,$25D6,$23DD,$728D,$0002,$25D7,$25D8,$7291,$0002
        dc.w    $25E9,$25EA,$72CA,$0001,$0020,$72CB,$0203,$1581,$72CE,$0004,$14C2,$14C3,$14CC,$14CD,$72E9,$0002
        dc.w    $13F7,$1584,$7309,$0001,$1585,$7312,$0001,$1523,$7328,$0002,$1586,$145B,$7348,$0001,$1587,$7368
        dc.w    $0001,$1588,$7388,$0001,$1589,$73A8,$0001,$158A,$73C8,$0002,$158B,$158C,$73E9,$0002,$158D,$158E
        dc.w    $73F2,$0001,$1501,$740A,$0003,$158F,$1590,$13DD,$7410,$0002,$14A2,$14EA,$742C,$0004,$1591,$1592
        dc.w    $149C,$149D,$0000
opening_103:
        dc.w    $71A8,$0001,$25F5,$71C8,$0001,$25CA,$720E,$0002,$23DD,$261C,$722E,$0002,$261E,$261F,$0000
opening_104:
        dc.w    $71A9,$0001,$2620,$71C9,$0001,$2621,$720F,$0004,$23DD,$25EA,$25E9,$25EA,$722F,$0002,$25F0,$25F4
        dc.w    $0000
opening_105:
        dc.w    $71A9,$0002,$25F6,$2620,$71C9,$0002,$25CB,$2621,$7210,$0002,$23DD,$23DD,$7230,$0002,$25F0,$2622
        dc.w    $0000
opening_106:
        dc.w    $71AA,$0002,$25F6,$25E8,$71CA,$0002,$25CB,$25FA,$72CE,$0002,$1491,$1492,$742E,$0002,$14AC,$14AD
        dc.w    $0000
opening_107:
        dc.w    $71AB,$0003,$25F6,$25F6,$2623,$71CB,$0003,$25CB,$25CB,$2624,$0000
opening_108:
        dc.w    $71AD,$0002,$25F6,$2605,$71CD,$0002,$25CB,$25CD,$0000
opening_109:
        dc.w    $71AE,$0002,$25F6,$25E8,$71CE,$0002,$25CB,$25FA,$0000
opening_110:
        dc.w    $71AF,$0002,$25F6,$2625,$71CF,$0002,$25CB,$2626,$7312,$0001,$1511,$73F2,$0001,$1530,$0000
opening_111:
        dc.w    $71B0,$0002,$25F6,$2625,$71D0,$0002,$25CB,$2626,$0000
opening_112:
        dc.w    $71B1,$0002,$25F6,$2627,$71D1,$0002,$25CB,$2628,$0000
opening_113:
        dc.w    $71B2,$0001,$25E8,$71D2,$0001,$25FA,$0000
opening_114:
        dc.w    $71B0,$0203,$2629,$0000
opening_115:
        dc.w    $718F,$0204,$262C,$71B0,$0003,$2630,$23DD,$25EA,$0000
opening_116:
        dc.w    $716E,$0204,$2631,$718E,$0001,$2509,$718F,$0203,$2635,$0000
opening_117:
        dc.w    $716D,$0204,$2638,$0000
opening_118:
        dc.w    $714C,$0204,$263C,$716D,$0001,$2640,$0000
opening_119:
        dc.w    $712A,$0204,$2641,$714B,$0204,$2645,$0000
opening_120:
        dc.w    $7109,$0204,$2649,$712A,$0204,$264D,$0000
opening_121:
        dc.w    $7108,$0204,$2651,$0000
opening_122:
        dc.w    $70E8,$0203,$2655,$7108,$0203,$2658,$0000
opening_123:
        dc.w    $70E8,$0002,$265B,$265C,$0000
opening_124:
        dc.w    $70C8,$0002,$265D,$265E,$70E8,$0002,$25D6,$265F,$0000
opening_125:
        dc.w    $70C8,$0001,$2660,$0000
opening_126:
        dc.w    $70C9,$0001,$2661,$70E9,$0001,$2662,$0000
opening_127:
        dc.w    $70C9,$0002,$264A,$2661,$70E9,$0002,$23DD,$2663,$0000
opening_128:
        dc.w    $70CA,$0002,$264A,$2602,$70EA,$0002,$23DD,$25EA,$0000
opening_129:
        dc.w    $70CB,$0003,$264A,$264A,$2664,$70EB,$0003,$23DD,$23DD,$2665,$0000
opening_130:
        dc.w    $70CD,$0002,$264A,$25C3,$70ED,$0002,$23DD,$25D8,$0000
opening_131:
        dc.w    $70CE,$0002,$264A,$2602,$70EE,$0002,$23DD,$25EA,$0000
opening_132:
        dc.w    $70CF,$0002,$264A,$2666,$70EF,$0002,$23DD,$261C,$0000
opening_133:
        dc.w    $70D0,$0002,$264A,$2666,$70F0,$0002,$23DD,$261C,$0000
opening_134:
        dc.w    $70D1,$0002,$264A,$2667,$70F1,$0002,$23DD,$2668,$0000
opening_135:
        dc.w    $70D2,$0001,$2602,$70F2,$0001,$25EA,$0000
opening_136:
        dc.w    $70D6,$0001,$2669,$70F6,$0001,$266A,$0000
opening_137:
        dc.w    $70D6,$0001,$266B,$70F6,$0001,$266C,$0000
opening_138:
        dc.w    $70D6,$0001,$264A,$70F6,$0001,$266D,$0000
opening_139:
        dc.w    $70D5,$0001,$2660,$70F5,$0002,$2615,$25D0,$7156,$0001,$266E,$7176,$0001,$266F,$0000
opening_140:
        dc.w    $70D5,$0001,$2669,$70F5,$0002,$266A,$2670,$7156,$0001,$2671,$7176,$0001,$2672,$0000
opening_141:
        dc.w    $70D5,$0001,$266B,$70F5,$0002,$266C,$2673,$7156,$0001,$2674,$7176,$0001,$2675,$0000
opening_142:
        dc.w    $70D5,$0001,$2676,$70F5,$0002,$2677,$2678,$7155,$0002,$265B,$2679,$7175,$0002,$267A,$267B,$71B6
        dc.w    $0001,$267C,$71D6,$0001,$267D,$71F6,$0001,$267E,$0000
opening_143:
        dc.w    $70D5,$0001,$25C2,$70F5,$0002,$267F,$2680,$7155,$0002,$266E,$2681,$7175,$0002,$266F,$2682,$71B6
        dc.w    $0001,$2683,$71D6,$0001,$2684,$71F6,$0001,$2685,$0000
opening_144:
        dc.w    $70D5,$0001,$264A,$70F5,$0002,$266D,$2686,$7155,$0002,$2671,$2687,$7175,$0002,$2672,$2688,$71B6
        dc.w    $0001,$2689,$71D6,$0001,$268A,$71F6,$0001,$268B,$0000
opening_145:
        dc.w    $7155,$0002,$268C,$268D,$7175,$0002,$268E,$268F,$71B5,$0001,$2690,$71D5,$0002,$25D6,$2691,$71F5
        dc.w    $0002,$25EF,$25C4,$7236,$0001,$2692,$7256,$0001,$266A,$0000
opening_146:
        dc.w    $70D4,$0001,$2693,$70F4,$0203,$2694,$7155,$0002,$2697,$2698,$7175,$0002,$2699,$269A,$71B5,$0001
        dc.w    $267C,$71D5,$0002,$267D,$269B,$71F5,$0002,$267E,$269C,$7236,$0001,$269D,$7256,$0001,$266C,$0000
opening_147:
        dc.w    $7155,$0002,$2674,$269E,$7175,$0002,$2675,$269F,$71B5,$0001,$2683,$71D5,$0002,$2684,$26A0,$71F5
        dc.w    $0002,$2685,$26A1,$7236,$0001,$26A2,$7256,$0001,$266D,$0000
opening_148:
        dc.w    $70D4,$0001,$2660,$70F4,$0003,$2615,$25D0,$0020,$71B5,$0001,$26A3,$71D5,$0002,$26A4,$26A5,$71F5
        dc.w    $0002,$26A6,$26A7,$7235,$0002,$25C0,$26A8,$7255,$0002,$2615,$25D0,$72B6,$0001,$26A9,$72D6,$0001
        dc.w    $26AA,$0000
opening_149:
        dc.w    $7154,$0203,$26AB,$7174,$0203,$26AE,$71B5,$0001,$25C8,$71D5,$0002,$26B1,$26B2,$71F5,$0002,$26B3
        dc.w    $26B4,$7235,$0002,$2692,$26B5,$7255,$0002,$266A,$2670,$72B6,$0001,$26B6,$72D6,$0001,$26B7,$0000
opening_150:
        dc.w    $71B5,$0001,$2689,$71D5,$0002,$268A,$268A,$71F5,$0002,$268B,$26B8,$7235,$0002,$269D,$26B9,$7255
        dc.w    $0002,$266C,$2673,$72B6,$0001,$26BA,$72D6,$0001,$26BB,$0000
opening_151:
        dc.w    $7154,$0003,$265B,$2679,$26BC,$7174,$0003,$267A,$267B,$26BD,$7235,$0002,$26BE,$26BF,$7255,$0002
        dc.w    $2677,$2678,$72B5,$0002,$265B,$26C0,$72D5,$0002,$26C1,$26C2,$7316,$0001,$267C,$7336,$0001,$26C3
        dc.w    $0000
opening_152:
        dc.w    $71B4,$0001,$26C4,$71D4,$0003,$26C5,$26C6,$26C6,$71F4,$0203,$26C7,$7235,$0002,$26CA,$26CB,$7255
        dc.w    $0002,$267F,$2680,$72B5,$0002,$26A9,$26CC,$72D5,$0002,$26AA,$26CD,$7316,$0001,$2683,$7336,$0001
        dc.w    $26CE,$0000
opening_153:
        dc.w    $7235,$0002,$26A2,$26A2,$7255,$0002,$266D,$2686,$72B5,$0002,$26B6,$26CF,$72D5,$0002,$26B7,$26D0
        dc.w    $7316,$0001,$2689,$7336,$0001,$25F0,$0000
opening_154:
        dc.w    $71B4,$0001,$2690,$71D4,$0003,$25D6,$2691,$2691,$71F4,$0003,$25EF,$25C4,$25EF,$72B5,$0002,$26D1
        dc.w    $26D2,$72D5,$0002,$26D3,$26D4,$7315,$0001,$2690,$7335,$0001,$25EF,$7376,$0001,$26D5,$7396,$0001
        dc.w    $26D6,$73B6,$0001,$26D7,$0000
opening_155:
        dc.w    $7234,$0003,$26D8,$26D9,$26D9,$7254,$0003,$2694,$2695,$26DA,$72B5,$0002,$26DB,$26DC,$72D5,$0002
        dc.w    $26DD,$26DE,$7315,$0001,$267C,$7335,$0001,$26C3,$7376,$0001,$26DF,$7396,$0001,$26E0,$73B6,$0001
        dc.w    $26E1,$0000
opening_156:
        dc.w    $72B5,$0002,$26BA,$26E2,$72D5,$0002,$26BB,$26E3,$7315,$0001,$2683,$7335,$0001,$26CE,$7376,$0001
        dc.w    $26E4,$7396,$0001,$26E5,$73B6,$0001,$26E6,$0000
opening_157:
        dc.w    $7234,$0003,$25C0,$26A8,$26A8,$7254,$0003,$2615,$25D0,$2615,$7315,$0001,$26A3,$7335,$0001,$26E7
        dc.w    $7375,$0002,$241F,$26E8,$7395,$0002,$26E9,$26EA,$73B5,$0002,$26EB,$26EC,$7416,$0001,$26ED,$7436
        dc.w    $0001,$26EE,$0000
opening_158:
        dc.w    $72B4,$0003,$26AB,$26EF,$26F0,$72D4,$0203,$26F1,$7315,$0001,$25C8,$7335,$0001,$25F1,$7375,$0002
        dc.w    $26D5,$26F4,$7395,$0002,$26D6,$26F5,$73B5,$0002,$26D7,$26F6,$7416,$0001,$26F7,$7436,$0001,$26F8
        dc.w    $0000
opening_159:
        dc.w    $7315,$0001,$2689,$7335,$0001,$25F0,$7375,$0002,$26DF,$26F9,$7395,$0002,$26E0,$26FA,$73B5,$0002
        dc.w    $26E1,$26FB,$7416,$0001,$26FC,$7436,$0001,$26FD,$0000
opening_160:
        dc.w    $72B4,$0003,$265B,$26C0,$26FE,$72D4,$0003,$26C1,$26C2,$26FF,$7375,$0002,$2700,$2701,$7395,$0002
        dc.w    $2702,$2400,$73B5,$0002,$2703,$2704,$7415,$0002,$2705,$2706,$7435,$0002,$2707,$2708,$0000
opening_161:
        dc.w    $7314,$0001,$26C4,$7334,$0001,$26C7,$7375,$0002,$2709,$270A,$7395,$0002,$270B,$270C,$73B5,$0002
        dc.w    $270D,$270E,$7415,$0002,$26ED,$270F,$7435,$0002,$26EE,$2710,$0000
opening_162:
        dc.w    $7375,$0002,$26E4,$2711,$7395,$0002,$26E5,$2712,$73B5,$0002,$26E6,$2713,$7415,$0002,$26F7,$2714
        dc.w    $7435,$0002,$26F8,$2715,$0000
opening_163:
        dc.w    $7314,$0001,$2690,$7334,$0001,$25EF,$7415,$0002,$2716,$2717,$7435,$0002,$2718,$2719,$0000
opening_164:
        dc.w    $7375,$0002,$271A,$271B,$7394,$0203,$271C,$73B4,$0003,$2431,$271F,$2720,$7415,$0002,$2721,$2722
        dc.w    $7435,$0002,$2723,$2724,$0000
opening_165:
        dc.w    $7415,$0002,$26FC,$2725,$7435,$0002,$26FD,$2726,$0000
opening_166:
        dc.w    $7374,$0003,$241F,$26E8,$2727,$7394,$0003,$26E9,$26EA,$2728,$73B4,$0003,$26EB,$26EC,$2729,$0000
opening_167:
        dc.w    $7414,$0203,$272A,$7435,$0002,$272D,$272E,$0000
opening_168:
        dc.w    $7414,$0003,$2705,$2706,$272F,$7434,$0003,$2707,$2708,$2730,$0000
opening_169:
        dc.w    $7291,$0002,$2731,$2732,$0000
opening_170:
        dc.w    $7271,$0002,$2731,$2732,$7291,$0002,$2733,$2734,$0000
opening_171:
        dc.w    $7251,$0002,$2731,$2732,$7271,$0002,$2733,$2734,$728D,$0002,$2735,$2736,$0000
opening_172:
        dc.w    $7231,$0002,$2737,$2732,$7251,$0002,$2733,$2734,$726D,$0002,$2735,$2736,$728D,$0002,$2738,$2739
        dc.w    $0000
opening_173:
        dc.w    $7210,$0003,$273A,$273B,$2732,$7230,$0003,$273C,$273D,$2734,$724D,$0002,$2735,$2736,$726D,$0002
        dc.w    $2738,$2739,$7288,$0002,$273E,$273B,$7291,$0002,$273F,$2740,$0000
opening_174:
        dc.w    $720E,$0005,$273A,$273B,$2741,$249B,$2734,$722D,$0004,$2742,$2743,$249D,$249D,$724D,$0002,$2738
        dc.w    $2739,$7268,$0002,$273E,$273B,$7271,$0002,$273F,$2740,$7288,$0002,$249A,$249B,$7291,$0002,$25E9
        dc.w    $25EA,$0000
opening_175:
        dc.w    $71D1,$0002,$2744,$2745,$720C,$0005,$273A,$273B,$2741,$249B,$249B,$722C,$0003,$273C,$2746,$2747
        dc.w    $7248,$0002,$273E,$273B,$7251,$0002,$273F,$2740,$7268,$0002,$249A,$249B,$7271,$0002,$25E9,$25EA
        dc.w    $728D,$0002,$2748,$2749,$0000
opening_176:
        dc.w    $71B0,$0003,$274A,$273B,$2732,$71CF,$0004,$2744,$274B,$248D,$274C,$720A,$0005,$273A,$273B,$2741
        dc.w    $249B,$249B,$7228,$0005,$273E,$273B,$273C,$249D,$249D,$7231,$0002,$274D,$2740,$7248,$0002,$249A
        dc.w    $249B,$7251,$0002,$25E9,$25EA,$726D,$0002,$2748,$2749,$728D,$0002,$25D7,$25D8,$0000
opening_177:
        dc.w    $7190,$0203,$274E,$71AE,$0203,$2751,$71B1,$0002,$249B,$2734,$71CD,$0004,$2744,$274B,$248D,$248D
        dc.w    $7208,$0005,$273E,$273B,$2741,$249B,$249B,$7211,$0002,$2754,$2740,$7228,$0003,$249A,$249B,$249D
        dc.w    $7230,$0003,$2755,$2756,$25EA,$724D,$0002,$2748,$2749,$726D,$0002,$25D7,$25D8,$7289,$0001,$2754
        dc.w    $0000
opening_178:
        dc.w    $7171,$0001,$2757,$718F,$0203,$2758,$71AC,$0005,$2751,$2752,$275B,$24C3,$275C,$71CB,$0004,$2744
        dc.w    $274B,$248D,$248D,$7208,$0003,$249A,$249B,$249B,$720F,$0004,$2754,$275D,$275E,$25EA,$722D,$0203
        dc.w    $275F,$7230,$0002,$25F0,$2622,$724D,$0002,$25D7,$25D8,$7269,$0001,$2754,$7288,$0002,$2762,$275E
        dc.w    $0000
opening_179:
        dc.w    $716E,$0203,$2763,$718E,$0203,$2766,$71AA,$0005,$2751,$2752,$275B,$24C3,$24C3,$71C9,$0004,$2744
        dc.w    $274B,$248D,$248D,$71D2,$0001,$2769,$720D,$0005,$2754,$275D,$275E,$23DD,$23DD,$722C,$0004,$2755
        dc.w    $276A,$261E,$25F0,$7249,$0001,$2754,$7268,$0002,$2762,$275E,$7288,$0002,$25D6,$23DD,$0000
opening_180:
        dc.w    $714E,$0002,$276B,$276C,$716E,$0203,$276D,$71A8,$0005,$2770,$2752,$275B,$24C3,$24C3,$71B1,$0002
        dc.w    $2754,$2740,$71C8,$0003,$248C,$248D,$248D,$71D0,$0003,$2771,$2772,$25FA,$720B,$0005,$2754,$275D
        dc.w    $275E,$23DD,$23DD,$7229,$0005,$2754,$2755,$2761,$25F0,$261B,$7248,$0002,$2762,$275E,$7268,$0002
        dc.w    $25D6,$23DD,$0000
opening_181:
        dc.w    $714D,$0203,$2773,$716D,$0002,$2776,$2777,$7191,$0002,$2778,$262F,$71A8,$0003,$24C2,$24C3,$24C3
        dc.w    $71AF,$0004,$2779,$277A,$275E,$25EA,$71CE,$0004,$2771,$2772,$25CB,$25CB,$7209,$0005,$2754,$275D
        dc.w    $275E,$23DD,$23DD,$7228,$0004,$2762,$275E,$25F0,$25F0,$7248,$0002,$25D6,$23DD,$0000
opening_182:
        dc.w    $70F0,$0003,$273A,$273B,$2732,$712C,$0002,$277B,$277C,$714C,$0203,$277D,$718F,$0203,$2780,$71AD
        dc.w    $0005,$2779,$2783,$25F6,$2630,$23DD,$71CC,$0004,$2771,$2772,$25CB,$25CB,$7208,$0004,$2762,$275E
        dc.w    $23DD,$23DD,$7228,$0002,$25D6,$23DD,$0000
opening_183:
        dc.w    $70D0,$0203,$2784,$70EE,$0005,$273A,$273B,$2741,$249B,$2734,$712B,$0203,$2787,$714B,$0002,$278A
        dc.w    $278B,$716F,$0003,$278C,$278D,$2634,$718F,$0003,$278E,$2636,$2637,$71AB,$0004,$2779,$2783,$25F6
        dc.w    $25F6,$71CA,$0004,$2771,$2772,$25CB,$25CB,$7208,$0002,$25D6,$23DD,$0000
opening_184:
        dc.w    $70CE,$0004,$2784,$2785,$2499,$2499,$70EC,$0005,$273A,$273B,$2741,$249B,$249B,$710A,$0203,$278F
        dc.w    $712A,$0203,$2792,$714F,$0001,$2795,$716E,$0003,$2796,$2797,$263B,$718E,$0002,$2509,$2635,$71A9
        dc.w    $0004,$2779,$2783,$25F6,$25F6,$71C8,$0004,$2798,$2772,$25CB,$25CB,$0000
opening_185:
        dc.w    $70CC,$0004,$2784,$2785,$2499,$2499,$70EA,$0005,$273A,$273B,$2741,$249B,$249B,$7109,$0203,$2799
        dc.w    $712A,$0001,$279C,$714D,$0003,$279D,$279E,$263F,$716D,$0003,$2640,$2639,$263A,$71A8,$0003,$25F5
        dc.w    $25F6,$25F6,$71C8,$0002,$25CA,$25CB,$0000
opening_186:
        dc.w    $70CA,$0004,$2784,$2785,$2499,$2499,$70E8,$0005,$273E,$273B,$2741,$249B,$249B,$70F1,$0002,$2754
        dc.w    $2740,$7108,$0203,$279F,$712D,$0001,$27A2,$714C,$0003,$27A3,$27A4,$2648,$0000
opening_187:
        dc.w    $70C8,$0004,$27A5,$2785,$2499,$2499,$70D1,$0002,$27A6,$2602,$70E8,$0003,$249A,$249B,$249B,$70EF
        dc.w    $0004,$2754,$275D,$275E,$25EA,$712B,$0003,$27A7,$27A8,$2650,$714B,$0203,$2645,$0000
opening_188:
        dc.w    $70C8,$0002,$2498,$2499,$70CF,$0003,$27A6,$264A,$264A,$70ED,$0005,$2754,$275D,$275E,$23DD,$23DD
        dc.w    $710B,$0002,$27A9,$264C,$712A,$0003,$27AA,$27AB,$264F,$0000
opening_189:
        dc.w    $70CD,$0003,$27A6,$264A,$264A,$70EB,$0005,$2754,$275D,$275E,$23DD,$23DD,$7109,$0003,$27AC,$27AD
        dc.w    $2654,$712A,$0002,$264D,$264E,$0000
opening_190:
        dc.w    $70CB,$0003,$27A6,$264A,$264A,$70E9,$0005,$2754,$275D,$275E,$23DD,$23DD,$7108,$0003,$27AE,$27AF
        dc.w    $265A,$0000
opening_191:
        dc.w    $70C9,$0003,$27A6,$264A,$264A,$70E8,$0004,$2762,$275E,$23DD,$23DD,$7108,$0002,$2658,$2659,$0000
opening_192:
        dc.w    $70C8,$0002,$2660,$264A,$70E8,$0002,$25D6,$23DD,$0000
opening_193:
        dc.w    $0000
opening_194:
        dc.w    $728D,$0001,$249C,$0000
opening_195:
        dc.w    $726D,$0001,$24CC,$0000
opening_196:
        dc.w    $726D,$0001,$2498,$728D,$0001,$24AC,$0000
opening_197:
        dc.w    $726D,$0001,$248A,$728D,$0001,$24A2,$0000
opening_198:
        dc.w    $726D,$0001,$24A0,$728D,$0001,$24C5,$0000
opening_199:
        dc.w    $726D,$0001,$2491,$728D,$0001,$249A,$0000
opening_200:
        dc.w    $724D,$0001,$24CC,$726D,$0001,$249A,$72AD,$0001,$249C,$0000
opening_201:
        dc.w    $724D,$0001,$24AA,$72AD,$0001,$248C,$0000
opening_202:
        dc.w    $724D,$0001,$24A0,$72AD,$0001,$24C5,$0000
opening_203:
        dc.w    $724D,$0001,$2491,$72AD,$0001,$249A,$0000
opening_204:
        dc.w    $722D,$0001,$24CC,$724D,$0001,$249A,$72CD,$0001,$249C,$0000
opening_205:
        dc.w    $722D,$0001,$248A,$72CD,$0001,$24A2,$0000
opening_206:
        dc.w    $722D,$0001,$2491,$72CD,$0001,$249A,$0000
opening_207:
        dc.w    $720D,$0001,$24CC,$722D,$0001,$249A,$72ED,$0001,$249C,$0000
opening_208:
        dc.w    $720D,$0001,$248A,$72ED,$0001,$24A2,$0000
opening_209:
        dc.w    $720D,$0001,$2491,$72ED,$0001,$249A,$0000
opening_210:
        dc.w    $71ED,$0001,$2498,$720D,$0001,$249A,$730D,$0001,$24AC,$0000
opening_211:
        dc.w    $71ED,$0001,$24A0,$730D,$0001,$24C5,$0000
opening_212:
        dc.w    $71ED,$0001,$249A,$730D,$0001,$249A,$732D,$0001,$24CF,$0000
opening_213:
        dc.w    $71CD,$0001,$24AA,$732D,$0001,$248C,$0000
opening_214:
        dc.w    $71CD,$0001,$24C2,$732D,$0001,$2493,$0000
opening_215:
        dc.w    $71AD,$0001,$2498,$71CD,$0001,$249A,$732D,$0001,$249A,$734D,$0001,$24AC,$0000
opening_216:
        dc.w    $71AD,$0001,$24A0,$734D,$0001,$24C5,$0000
opening_217:
        dc.w    $71AD,$0001,$249A,$734D,$0001,$249A,$736D,$0001,$24CF,$0000
opening_218:
        dc.w    $718D,$0001,$24AA,$736D,$0001,$248C,$0000
opening_219:
        dc.w    $718D,$0001,$24C2,$736D,$0001,$2493,$0000
opening_220:
        dc.w    $716D,$0001,$24CC,$718D,$0001,$249A,$736D,$0001,$249A,$738D,$0001,$249C,$0000
opening_221:
        dc.w    $716D,$0001,$24A0,$738D,$0001,$24C5,$0000
opening_222:
        dc.w    $716D,$0001,$249A,$738D,$0001,$249A,$73AD,$0001,$24CF,$0000
opening_223:
        dc.w    $714D,$0001,$24AA,$73AD,$0001,$248C,$0000
opening_224:
        dc.w    $714D,$0001,$24A0,$73AD,$0001,$24C5,$0000
opening_225:
        dc.w    $714D,$0001,$249A,$73AD,$0001,$249A,$73CD,$0001,$24CF,$0000
opening_226:
        dc.w    $712D,$0001,$24AA,$73CD,$0001,$248C,$0000
opening_227:
        dc.w    $712D,$0001,$24C2,$73CD,$0001,$2493,$0000
opening_228:
        dc.w    $712D,$0001,$249A,$73CD,$0001,$249A,$73ED,$0001,$24CF,$0000
opening_229:
        dc.w    $710D,$0001,$24AA,$73ED,$0001,$248C,$0000
opening_230:
        dc.w    $710D,$0001,$24A0,$736E,$0002,$1491,$1492,$738E,$0002,$14AC,$14AD,$73ED,$0001,$24C5,$0000
opening_231:
        dc.w    $710D,$0001,$2491,$734E,$0002,$148A,$148B,$736E,$0002,$149A,$149B,$738E,$0002,$149A,$149B,$73ED
        dc.w    $0001,$249A,$0000
opening_232:
        dc.w    $70ED,$0001,$24CC,$710D,$0001,$249A,$732E,$0002,$14CC,$14D6,$734E,$0002,$149A,$149B,$73AE,$0002
        dc.w    $14A2,$14A3,$740D,$0001,$249C,$0000
opening_233:
        dc.w    $70ED,$0001,$24AA,$732E,$0002,$14A0,$14A1,$73AE,$0002,$149A,$149B,$73CE,$0002,$14CF,$14DD,$740D
        dc.w    $0001,$248C,$0000
opening_234:
        dc.w    $70ED,$0001,$248A,$730E,$0002,$14CC,$14D6,$732E,$0002,$149A,$149B,$73CE,$0002,$14A2,$14A3,$740D
        dc.w    $0001,$24A2,$0000
opening_235:
        dc.w    $70ED,$0001,$24C2,$730E,$0002,$148A,$148B,$73CE,$0002,$149A,$149B,$740D,$0001,$2493,$0000
opening_236:
        dc.w    $70ED,$0001,$2491,$730E,$0002,$1491,$1492,$73EE,$0002,$14AC,$14AD,$740D,$0001,$249A,$0000
opening_237:
        dc.w    $70ED,$0001,$249A,$72EE,$0002,$1498,$1499,$730E,$0002,$149A,$149B,$73EE,$0002,$14C5,$14C7,$742D
        dc.w    $0001,$24CF,$0000
opening_238:
        dc.w    $70CD,$0001,$24CC,$72EE,$0002,$148A,$148B,$7370,$0002,$1491,$14F1,$7390,$0002,$14AC,$14BD,$73EE
        dc.w    $0002,$149A,$149B,$742D,$0001,$249C,$0000
opening_239:
        dc.w    $70CD,$0001,$2498,$72EE,$0002,$14C2,$14C3,$7350,$0002,$14AA,$14BC,$7370,$0002,$149A,$14CE,$7390
        dc.w    $0002,$1493,$14F2,$740E,$0002,$149C,$149D,$742D,$0001,$24AC,$0000
opening_240:
        dc.w    $72EE,$0002,$149A,$149B,$7350,$0002,$1491,$14F1,$7390,$0002,$149A,$14CE,$73B0,$0002,$14AC,$14BD
        dc.w    $740E,$0002,$148C,$148D,$0000
opening_241:
        dc.w    $72CE,$0002,$14CC,$14D6,$7330,$0002,$1498,$150C,$7350,$0002,$149A,$14CE,$73B0,$0002,$14C5,$14C6
        dc.w    $740E,$0002,$14A2,$14A3,$0000
opening_242:
        dc.w    $72CE,$0002,$14AA,$14AB,$7330,$0002,$14C2,$14C4,$73B0,$0002,$149A,$14CE,$73D0,$0002,$149C,$150F
        dc.w    $740E,$0002,$1493,$1494,$0000
opening_243:
        dc.w    $72CE,$0002,$148A,$148B,$7310,$0002,$14CC,$14CD,$7330,$0002,$149A,$14CE,$73D0,$0002,$14A2,$14EA
        dc.w    $740E,$0002,$149A,$149B,$0000
opening_244:
        dc.w    $72CE,$0002,$14A0,$14A1,$7310,$0002,$14AA,$14BC,$73D0,$0002,$1493,$14F2,$742E,$0002,$14CF,$14DD
        dc.w    $0000
opening_245:
        dc.w    $7310,$0002,$14A0,$14E9,$73D0,$0002,$149A,$14CE,$73F0,$0002,$14CF,$14D0,$0000
opening_246:
        dc.w    $72CE,$0002,$14C2,$14C3,$7310,$0002,$1491,$14F1,$7372,$0001,$150D,$7392,$0001,$1516,$73F0,$0002
        dc.w    $14AC,$14BD,$742E,$0002,$149C,$149D,$0000
opening_247:
        dc.w    $72F0,$0002,$14CC,$14CD,$7310,$0002,$149A,$14CE,$7352,$0001,$1514,$7372,$0001,$1515,$7392,$0001
        dc.w    $150E,$73F0,$0002,$14A2,$14EA,$0000
opening_248:
        dc.w    $72CE,$0002,$1491,$1492,$72F0,$0002,$14AA,$14BC,$7352,$0001,$1519,$7392,$0001,$1515,$73F0,$0002
        dc.w    $1493,$14F2,$742E,$0002,$14AC,$14AD,$0000
opening_249:
        dc.w    $72F0,$0002,$148A,$14D8,$7352,$0001,$1523,$73B2,$0001,$1501,$73F0,$0002,$149A,$14CE,$0000
opening_250:
        dc.w    $72F0,$0002,$14A0,$14E9,$7332,$0001,$1514,$7352,$0001,$1515,$73B2,$0001,$150E,$7410,$0002,$14CF
        dc.w    $14D0,$0000
opening_251:
        dc.w    $72F0,$0002,$14C2,$14C4,$7332,$0001,$152F,$73B2,$0001,$1512,$7410,$0002,$149C,$150F,$0000
opening_252:
        dc.w    $72F0,$0002,$1491,$14F1,$7332,$0001,$150D,$73B2,$0001,$1515,$73D2,$0001,$1516,$7410,$0002,$14AC
        dc.w    $14BD,$0000
opening_253:
        dc.w    $72F0,$0002,$149A,$14CE,$7332,$0001,$1523,$73D2,$0001,$1501,$7410,$0002,$148C,$14D9,$0000
opening_254:
        dc.w    $7332,$0001,$1515,$73D2,$0001,$151A,$0000
opening_255:
        dc.w    $7312,$0001,$1514,$73D2,$0001,$150E,$0000
opening_256:
        dc.w    $72D0,$0002,$14CC,$14CD,$7312,$0001,$14FF,$73D2,$0001,$1524,$7410,$0002,$14A2,$14EA,$0000
opening_257:
        dc.w    $7312,$0001,$152F,$73D2,$0001,$1512,$0000
opening_258:
        dc.w    $7312,$0001,$1519,$73D2,$0001,$1515,$0000
opening_259:
        dc.w    $7312,$0001,$150D,$73F2,$0001,$1516,$0000
opening_260:
        dc.w    $7312,$0001,$1523,$73F2,$0001,$1501,$0000
opening_261:
        dc.w    $7312,$0001,$1511,$73F2,$0001,$1530,$0000
opening_262:
        dc.w    $736D,$0001,$13DD,$738D,$0001,$13DD,$0000
opening_263:
        dc.w    $732D,$0001,$13DD,$734D,$0001,$13DD,$73AD,$0001,$13DD,$73CD,$0001,$13DD,$0000
opening_264:
        dc.w    $70CD,$0001,$0020,$72ED,$0001,$13DD,$730D,$0001,$13DD,$73ED,$0001,$13DD,$740D,$0001,$13DD,$0000
opening_265:
        dc.w    $70ED,$0001,$2491,$72CD,$0001,$1583,$742D,$0001,$1592,$0000
opening_266:
        dc.w    $70ED,$0001,$248A,$0000
opening_267:
        dc.w    $70ED,$0001,$24CC,$0000
opening_268:
        dc.w    $70ED,$0001,$0020,$710D,$0001,$24A0,$0000
opening_269:
        dc.w    $710D,$0001,$24CC,$0000
opening_270:
        dc.w    $710D,$0001,$0020,$712D,$0001,$248A,$736C,$0001,$13DD,$738C,$0001,$13DD,$0000
opening_271:
        dc.w    $712D,$0001,$0020,$714D,$0001,$2491,$732C,$0001,$13DD,$734C,$0001,$13DD,$73AC,$0001,$13DD,$73CC
        dc.w    $0001,$13DD,$0000
opening_272:
        dc.w    $714D,$0001,$2498,$720D,$0002,$23DD,$23DD,$722D,$0002,$261B,$261E,$72EC,$0001,$13DD,$730C,$0001
        dc.w    $13DD,$73EC,$0001,$13DD,$740C,$0001,$13DD,$0000
opening_273:
        dc.w    $714D,$0001,$0020,$716D,$0001,$24A0,$72CC,$0001,$1582,$742C,$0001,$1591,$0000
opening_274:
        dc.w    $716D,$0001,$0020,$718D,$0001,$2491,$720C,$0001,$23DD,$720F,$0001,$23DD,$722C,$0001,$25F0,$722F
        dc.w    $0001,$25F0,$0000
opening_275:
        dc.w    $718D,$0001,$24CC,$0000
opening_276:
        dc.w    $718D,$0001,$0020,$71AD,$0001,$24AA,$720B,$0001,$23DD,$7210,$0001,$23DD,$722B,$0001,$25F0,$7230
        dc.w    $0001,$25F0,$0000
opening_277:
        dc.w    $71AD,$0001,$0020,$71CD,$0001,$248A,$0000
opening_278:
        dc.w    $71CD,$0001,$0020,$71ED,$0001,$24C2,$720A,$0001,$23DD,$7211,$0001,$23DD,$722A,$0001,$25F0,$7231
        dc.w    $0001,$2622,$736B,$0001,$13DD,$738B,$0001,$13DD,$0000
opening_279:
        dc.w    $71ED,$0001,$0020,$732B,$0001,$13DD,$734B,$0001,$13DD,$73AB,$0001,$13DD,$73CB,$0001,$13DD,$0000
opening_280:
        dc.w    $7209,$0001,$23DD,$7212,$0001,$25EA,$7229,$0001,$23DD,$7232,$0001,$25EA,$72EB,$0001,$13DD,$730B
        dc.w    $0001,$13DD,$73EB,$0001,$13DD,$740B,$0001,$1590,$0000
opening_281:
        dc.w    $72CB,$0001,$1581,$0000
opening_282:
        dc.w    $7208,$0001,$25D6,$7228,$0001,$25D6,$724D,$0001,$2491,$0000
opening_283:
        dc.w    $724D,$0001,$2498,$0000
opening_284:
        dc.w    $724D,$0001,$0020,$726D,$0001,$24A0,$0000
opening_285:
        dc.w    $724D,$0002,$25CC,$25CD,$726D,$0001,$0020,$0000
opening_286:
        dc.w    $724D,$0002,$2617,$2618,$728D,$0001,$248A,$736A,$0001,$13DD,$738A,$0001,$13DD,$0000
opening_287:
        dc.w    $724D,$0002,$25D7,$25D8,$726D,$0002,$25F1,$25F2,$728D,$0001,$0020,$732A,$0001,$13DD,$734A,$0001
        dc.w    $13DD,$73AA,$0001,$13DD,$73CA,$0001,$13DD,$0000
opening_288:
        dc.w    $7248,$0002,$25CA,$25CB,$7251,$0002,$25F9,$25FA,$726D,$0002,$260F,$2610,$72AD,$0001,$24A0,$72EA
        dc.w    $0001,$1584,$730A,$0001,$13DD,$73EA,$0001,$158E,$740A,$0001,$158F,$0000
opening_289:
        dc.w    $7248,$0002,$2615,$2616,$7251,$0002,$2619,$261A,$726D,$0002,$2617,$2618,$72AD,$0001,$2498,$0000
opening_290:
        dc.w    $7248,$0002,$25D6,$23DD,$7251,$0002,$25E9,$25EA,$7268,$0002,$25EF,$25F0,$726D,$0002,$25D7,$25D8
        dc.w    $7271,$0002,$25F3,$25F4,$728D,$0002,$25C6,$25C7,$72AD,$0001,$24CC,$0000
opening_291:
        dc.w    $7268,$0002,$260D,$260E,$7271,$0002,$2611,$2612,$728D,$0002,$25DF,$25E0,$72AD,$0001,$0020,$0000
opening_292:
        dc.w    $7268,$0002,$2615,$2616,$7271,$0002,$2619,$261A,$728D,$0002,$25CC,$25CD,$0000
opening_293:
        dc.w    $7268,$0002,$25D6,$23DD,$7271,$0002,$25E9,$25EA,$7288,$0002,$25C4,$25C5,$728D,$0002,$260F,$2610
        dc.w    $7291,$0002,$25DB,$25DC,$0000
opening_294:
        dc.w    $7288,$0002,$25DD,$25DE,$728D,$0002,$25D2,$25D3,$7291,$0002,$25E1,$25E2,$7369,$0001,$13DD,$7389
        dc.w    $0001,$13DD,$0000
opening_295:
        dc.w    $7288,$0002,$25CA,$25CB,$728D,$0002,$2617,$2618,$7291,$0002,$25F9,$25FA,$7329,$0001,$145B,$7349
        dc.w    $0001,$13DD,$73A9,$0001,$13DD,$73C9,$0001,$158C,$0000
opening_296:
        dc.w    $7288,$0002,$260D,$260E,$7291,$0002,$2611,$2612,$72E9,$0001,$13F7,$7309,$0001,$1585,$73E9,$0001
        dc.w    $158D,$0000
opening_297:
        dc.w    $7288,$0002,$25D0,$25D1,$7291,$0002,$25E5,$25E6,$0000
opening_298:
        dc.w    $7288,$0002,$2615,$2616,$728D,$0002,$25D7,$25D8,$7291,$0002,$2619,$261A,$0000
opening_299:
        dc.w    $70CD,$0002,$264A,$264A,$70ED,$0002,$23DD,$23DD,$712D,$0001,$2650,$714D,$0002,$2647,$2648,$716D
        dc.w    $0002,$2640,$2639,$718E,$0001,$2509,$71AD,$0002,$25F6,$25F6,$71CD,$0002,$25CB,$25CB,$0000
opening_300:
        dc.w    $7288,$0002,$25D6,$23DD,$7291,$0002,$25E9,$25EA,$0000
opening_301:
        dc.w    $70CC,$0001,$264A,$70CF,$0001,$264A,$70EC,$0001,$23DD,$70EF,$0001,$23DD,$710C,$0001,$264C,$712C
        dc.w    $0001,$264F,$714C,$0001,$2646,$714F,$0001,$263F,$716F,$0001,$263A,$718F,$0001,$2635,$71AC,$0001
        dc.w    $25F6,$71AF,$0001,$25F6,$71CC,$0001,$25CB,$71CF,$0001,$25CB,$7368,$0001,$1588,$7388,$0001,$1589
        dc.w    $0000
opening_302:
        dc.w    $7328,$0001,$1586,$7348,$0001,$1587,$73A8,$0001,$158A,$73C8,$0001,$158B,$0000
opening_303:
        dc.w    $70CB,$0001,$264A,$70D0,$0001,$264A,$70EB,$0001,$23DD,$70F0,$0001,$23DD,$710B,$0001,$2654,$712B
        dc.w    $0001,$264E,$714B,$0001,$2645,$7170,$0001,$263B,$7190,$0001,$2636,$71AB,$0001,$25F6,$71B0,$0001
        dc.w    $2630,$71CB,$0001,$25CB,$71D0,$0001,$25CB,$0000
opening_304:
        dc.w    $70CA,$0001,$264A,$70D1,$0001,$264A,$70EA,$0001,$23DD,$70F1,$0001,$23DD,$710A,$0001,$265A,$712A
        dc.w    $0001,$264D,$7171,$0001,$2634,$7191,$0001,$2637,$71AA,$0001,$25F6,$71B1,$0001,$23DD,$71CA,$0001
        dc.w    $25CB,$71D1,$0001,$25CB,$0000
opening_305:
        dc.w    $70C9,$0001,$264A,$70D2,$0001,$2602,$70E9,$0001,$23DD,$70F2,$0001,$25EA,$7109,$0001,$2659,$7192
        dc.w    $0001,$262F,$71A9,$0001,$25F6,$71B2,$0001,$25EA,$71C9,$0001,$25CB,$71D2,$0001,$25FA,$0000
opening_306:
        dc.w    $70C8,$0001,$2660,$70E8,$0001,$25D6,$7108,$0001,$2658,$71A8,$0001,$25F5,$71C8,$0001,$25CA,$0000
opening_307:
        dc.w    $7295,$0001,$249C,$0000
opening_308:
        dc.w    $7235,$0001,$2498,$7255,$0001,$249A,$7275,$0001,$249A,$7295,$0001,$249A,$72B5,$0001,$249A,$72D5
        dc.w    $0001,$24AC,$0000
opening_309:
        dc.w    $71F5,$0001,$24AA,$7215,$0001,$249A,$7235,$0001,$249A,$72D5,$0001,$249A,$72F5,$0001,$249A,$7315
        dc.w    $0001,$248C,$0000
opening_310:
        dc.w    $71B5,$0001,$2498,$71D5,$0001,$249A,$71F5,$0001,$249A,$7315,$0001,$249A,$7335,$0001,$249A,$7355
        dc.w    $0001,$24AC,$0000
opening_311:
        dc.w    $7195,$0001,$2491,$71B5,$0001,$249A,$7355,$0001,$249A,$7375,$0001,$249A,$0000
opening_312:
        dc.w    $7155,$0001,$2498,$7175,$0001,$249A,$7195,$0001,$249A,$7395,$0001,$249A,$73B5,$0001,$24AC,$0000
opening_313:
        dc.w    $7135,$0001,$248A,$7155,$0001,$249A,$73B5,$0001,$249A,$73D5,$0001,$24A2,$0000
opening_314:
        dc.w    $7115,$0001,$248A,$7135,$0001,$249A,$73D5,$0001,$249A,$73F5,$0001,$24A2,$0000
opening_315:
        dc.w    $70F5,$0001,$2498,$7115,$0001,$249A,$73F5,$0001,$249A,$7415,$0001,$24AC,$0000
opening_316:
        dc.w    $70F5,$0001,$24C2,$7415,$0001,$2493,$0000
opening_317:
        dc.w    $70D5,$0001,$24CC,$70F5,$0001,$249A,$7415,$0001,$249A,$7435,$0001,$249C,$0000
opening_318:
        dc.w    $70D4,$0003,$2660,$264A,$264A,$7435,$0001,$24AC,$0000
opening_319:
        dc.w    $70F4,$0002,$2615,$25D0,$0000
opening_320:
        dc.w    $7115,$0001,$0020,$0000
opening_321:
        dc.w    $7135,$0001,$0020,$0000
opening_322:
        dc.w    $7154,$0003,$265B,$2679,$26BC,$0000
opening_323:
        dc.w    $7174,$0003,$267A,$267B,$26BD,$0000
opening_324:
        dc.w    $7195,$0001,$0020,$0000
opening_325:
        dc.w    $71B4,$0003,$2690,$2689,$2689,$0000
opening_326:
        dc.w    $71D4,$0003,$25D6,$2691,$2691,$0000
opening_327:
        dc.w    $71F4,$0003,$25EF,$25C4,$25EF,$0000
opening_328:
        dc.w    $7215,$0001,$0020,$0000
opening_329:
        dc.w    $7234,$0003,$25C0,$26A8,$26A8,$0000
opening_330:
        dc.w    $7254,$0003,$2615,$25D0,$2615,$0000
opening_331:
        dc.w    $7275,$0001,$0020,$0000
opening_332:
        dc.w    $7295,$0001,$0020,$0000
opening_333:
        dc.w    $72B4,$0003,$265B,$26C0,$26FE,$0000
opening_334:
        dc.w    $72D4,$0003,$26C1,$26C2,$26FF,$0000
opening_335:
        dc.w    $72F5,$0001,$0020,$0000
opening_336:
        dc.w    $7314,$0003,$2690,$2689,$2689,$0000
opening_337:
        dc.w    $7334,$0003,$25EF,$25F0,$25F0,$0000
opening_338:
        dc.w    $7355,$0001,$0020,$0000
opening_339:
        dc.w    $7374,$0003,$241F,$26E8,$2727,$0000
opening_340:
        dc.w    $7394,$0003,$26E9,$26EA,$2728,$0000
opening_341:
        dc.w    $73B4,$0003,$26EB,$26EC,$2729,$0000
opening_342:
        dc.w    $73D5,$0001,$0020,$0000
opening_343:
        dc.w    $73F5,$0001,$0020,$0000
opening_344:
        dc.w    $7414,$0003,$2705,$2706,$272F,$0000
opening_345:
        dc.w    $7434,$0003,$2707,$2708,$2730,$0000
opening_346:
        dc.w    $70D7,$0001,$2498,$0000
opening_347:
        dc.w    $70D7,$0001,$0020,$0000
opening_348:
        dc.w    $70D7,$0001,$2498,$70F7,$0001,$249A,$7117,$0001,$248C,$0000
opening_349:
        dc.w    $7117,$0001,$249A,$7137,$0001,$24C5,$0000
opening_350:
        dc.w    $7137,$0001,$249A,$7157,$0001,$249A,$7177,$0001,$249C,$0000
opening_351:
        dc.w    $70D7,$0001,$0020,$7177,$0001,$249A,$7197,$0001,$2493,$0000
opening_352:
        dc.w    $70F7,$0001,$2498,$7197,$0001,$249A,$71B7,$0001,$249A,$71D7,$0001,$24C5,$0000
opening_353:
        dc.w    $70F7,$0001,$0020,$7117,$0001,$2498,$71D7,$0001,$249A,$71F7,$0001,$249A,$7217,$0001,$24C5,$0000
opening_354:
        dc.w    $7117,$0001,$0020,$7137,$0001,$0020,$7217,$0001,$249A,$7237,$0001,$249A,$7257,$0001,$2493,$0000
opening_355:
        dc.w    $7157,$0001,$0020,$7177,$0001,$248A,$7257,$0001,$249A,$7277,$0001,$249A,$7297,$0001,$2493,$0000
opening_356:
        dc.w    $7177,$0001,$0020,$7197,$0001,$0020,$71B7,$0001,$24C2,$7297,$0001,$249A,$72B7,$0001,$249A,$72D7
        dc.w    $0001,$249A,$0000
opening_357:
        dc.w    $71B7,$0001,$0020,$71D7,$0001,$0020,$71F7,$0001,$2491,$72F7,$0001,$249A,$7317,$0001,$249A,$0000
opening_358:
        dc.w    $71F7,$0001,$0020,$7217,$0001,$0020,$7237,$0001,$2491,$7337,$0001,$249A,$7357,$0001,$2493,$0000
opening_359:
        dc.w    $7237,$0001,$0020,$7257,$0001,$0020,$7277,$0001,$24C2,$7357,$0001,$249A,$7377,$0001,$249A,$7397
        dc.w    $0001,$24A2,$0000
opening_360:
        dc.w    $7277,$0001,$0020,$7297,$0001,$0020,$72B7,$0001,$24C2,$7397,$0001,$249A,$73B7,$0001,$249A,$73D7
        dc.w    $0001,$24CF,$0000
opening_361:
        dc.w    $72B7,$0001,$0020,$72D7,$0001,$0020,$72F7,$0001,$24A0,$73D7,$0001,$249A,$73F7,$0001,$24AC,$0000
opening_362:
        dc.w    $72F7,$0001,$0020,$7317,$0001,$0020,$7337,$0001,$24A0,$73F7,$0001,$249A,$7417,$0001,$24AC,$0000
opening_363:
        dc.w    $7337,$0001,$0020,$7357,$0001,$0020,$7377,$0001,$24C2,$7417,$0001,$249A,$7437,$0001,$24CF,$0000
opening_364:
        dc.w    $7377,$0001,$0020,$7397,$0001,$24CC,$7437,$0001,$24AC,$0000
opening_365:
        dc.w    $7397,$0001,$0020,$73B7,$0001,$0020,$73D7,$0001,$24A0,$0000
opening_366:
        dc.w    $73D7,$0001,$0020,$73F7,$0001,$24AA,$0000
opening_367:
        dc.w    $73F7,$0001,$0020,$7417,$0001,$0020,$7437,$0001,$0020,$0000
opening_368:
        dc.w    $0000
opening_369:
        dc.w    $72CB,$0203,$1581,$72CE,$0004,$1491,$1492,$14CC,$14CD,$72E9,$0002,$13F7,$1584,$72EB,$0103,$13DD
        dc.w    $72EE,$0004,$149A,$149B,$149A,$14CE,$7309,$0001,$1585,$730A,$0104,$13DD,$730E,$0005,$149A,$149B
        dc.w    $149A,$14CE,$1511,$7328,$0002,$1586,$145B,$732A,$0104,$13DD,$732E,$0005,$149A,$149B,$149A,$14CE
        dc.w    $1515,$7348,$0001,$1587,$7349,$0105,$13DD,$734E,$0005,$149A,$149B,$149A,$14CE,$1515,$7368,$0001
        dc.w    $1588,$7369,$0105,$13DD,$736E,$0005,$149A,$149B,$149A,$14CE,$1515,$7388,$0001,$1589,$7389,$0105
        dc.w    $13DD,$738E,$0005,$149A,$149B,$149A,$14CE,$1515,$73A8,$0001,$158A,$73A9,$0105,$13DD,$73AE,$0005
        dc.w    $149A,$149B,$149A,$14CE,$1515,$73C8,$0002,$158B,$158C,$73CA,$0104,$13DD,$73CE,$0005,$149A,$149B
        dc.w    $149A,$14CE,$1515,$73E9,$0002,$158D,$158E,$73EB,$0103,$13DD,$73EE,$0005,$149A,$149B,$149A,$14CE
        dc.w    $1530,$740A,$0008,$158F,$1590,$13DD,$13DD,$149A,$149B,$14A2,$14EA,$742C,$0004,$1591,$1592,$14AC
        dc.w    $14AD,$0000
opening_370:
        dc.w    $70C8,$0001,$2498,$70C9,$0109,$2499,$70D2,$0001,$2786,$70E8,$0001,$249A,$70E9,$0109,$249B,$70F2
        dc.w    $0001,$2734,$7108,$0203,$279F,$710B,$0002,$279B,$2791,$712A,$0004,$279C,$2793,$2794,$2789,$714B
        dc.w    $0005,$278A,$278B,$277E,$277F,$2775,$716D,$0005,$2776,$2777,$276E,$276F,$2757,$718E,$0203,$2766
        dc.w    $7191,$0002,$275A,$2750,$71A8,$0001,$24C2,$71A9,$0107,$24C3,$71B0,$0003,$275C,$249B,$2734,$71C8
        dc.w    $0001,$248C,$71C9,$0109,$248D,$71D2,$0001,$274C,$7208,$0001,$25D6,$7209,$0109,$23DD,$7212,$0001
        dc.w    $25EA,$7228,$0002,$25D6,$23DD,$722A,$0103,$25F0,$722D,$0006,$261B,$261E,$25F0,$25F0,$2622,$25EA
        dc.w    $7248,$0002,$25D6,$23DD,$724D,$0002,$25D7,$25D8,$7251,$0002,$25E9,$25EA,$7268,$0002,$25D6,$23DD
        dc.w    $726D,$0002,$25D7,$25D8,$7271,$0002,$25E9,$25EA,$7288,$0002,$25D6,$23DD,$728D,$0002,$25D7,$25D8
        dc.w    $7291,$0002,$25E9,$25EA,$0000
opening_371:
        dc.w    $70D4,$0003,$2660,$264A,$264A,$70F4,$0002,$2615,$25D0,$7154,$0003,$265B,$2679,$26BC,$7174,$0003
        dc.w    $267A,$267B,$26BD,$71B4,$0003,$2690,$2689,$2689,$71D4,$0003,$25D6,$2691,$2691,$71F4,$0003,$25EF
        dc.w    $25C4,$25EF,$7208,$0001,$249A,$7209,$0109,$249B,$7212,$0001,$2734,$7228,$0002,$249A,$249B,$722A
        dc.w    $0103,$249D,$722D,$0006,$2746,$2747,$249D,$249D,$273D,$2734,$7234,$0003,$25C0,$26A8,$26A8,$7248
        dc.w    $0002,$249A,$249B,$724D,$0002,$2738,$2739,$7251,$0002,$2733,$2734,$7254,$0003,$2615,$25D0,$2615
        dc.w    $7268,$0002,$249A,$249B,$726D,$0002,$2738,$2739,$7271,$0002,$2733,$2734,$7288,$0002,$249A,$249B
        dc.w    $728D,$0002,$2738,$2739,$7291,$0002,$2733,$2734,$72B4,$0003,$265B,$26C0,$26FE,$72D4,$0003,$26C1
        dc.w    $26C2,$26FF,$7314,$0003,$2690,$2689,$2689,$7334,$0003,$25EF,$25F0,$25F0,$7374,$0003,$241F,$26E8
        dc.w    $2727,$7394,$0003,$26E9,$26EA,$2728,$73B4,$0003,$26EB,$26EC,$2729,$7414,$0003,$2705,$2706,$272F
        dc.w    $7434,$0003,$2707,$2708,$2730,$0000
opening_372:
        dc.w    $70C8,$0001,$2660,$70C9,$0109,$264A,$70D2,$0001,$2602,$70E8,$0001,$25D6,$70E9,$0109,$23DD,$70F2
        dc.w    $0001,$25EA,$7108,$0203,$2658,$710B,$0002,$2654,$264C,$712A,$0204,$264D,$714B,$0204,$2645,$714F
        dc.w    $0001,$263F,$716D,$0001,$2640,$716E,$0203,$2639,$7171,$0001,$2634,$718E,$0001,$2509,$718F,$0203
        dc.w    $2635,$7192,$0001,$262F,$71A8,$0001,$25F5,$71A9,$0107,$25F6,$71B0,$0003,$2630,$23DD,$25EA,$71C8
        dc.w    $0001,$25CA,$71C9,$0109,$25CB,$71D2,$0001,$25FA,$0000
opening_373:
        dc.w    $7208,$0001,$25D6,$7209,$0109,$23DD,$7212,$0001,$25EA,$7228,$0002,$25D6,$23DD,$722A,$0103,$25F0
        dc.w    $722D,$0006,$261B,$261E,$25F0,$25F0,$2622,$25EA,$7248,$0002,$25D6,$23DD,$724D,$0002,$25D7,$25D8
        dc.w    $7251,$0002,$25E9,$25EA,$7268,$0002,$25D6,$23DD,$726D,$0002,$25D7,$25D8,$7271,$0002,$25E9,$25EA
        dc.w    $7288,$0002,$25D6,$23DD,$728D,$0002,$25D7,$25D8,$7291,$0002,$25E9,$25EA,$0000
opening_last:                           ; the last picture, from an empty screen
        dc.w    $70C8,$0001,$2660,$70C9,$0109,$264A,$70D2,$0001,$2602,$70D4,$0003,$2660,$264A,$264A,$70E8,$0001
        dc.w    $25D6,$70E9,$0109,$23DD,$70F2,$0001,$25EA,$70F4,$0002,$2615,$25D0,$7108,$0203,$2658,$710B,$0002
        dc.w    $2654,$264C,$712A,$0204,$264D,$714B,$0204,$2645,$714F,$0001,$263F,$7154,$0003,$265B,$2679,$26BC
        dc.w    $716D,$0001,$2640,$716E,$0203,$2639,$7171,$0001,$2634,$7174,$0003,$267A,$267B,$26BD,$718E,$0001
        dc.w    $2509,$718F,$0203,$2635,$7192,$0001,$262F,$71A8,$0001,$25F5,$71A9,$0107,$25F6,$71B0,$0003,$2630
        dc.w    $23DD,$25EA,$71B4,$0003,$2690,$2689,$2689,$71C8,$0001,$25CA,$71C9,$0109,$25CB,$71D2,$0001,$25FA
        dc.w    $71D4,$0003,$25D6,$2691,$2691,$71F4,$0003,$25EF,$25C4,$25EF,$7208,$0001,$25D6,$7209,$0109,$23DD
        dc.w    $7212,$0001,$25EA,$7228,$0002,$25D6,$23DD,$722A,$0103,$25F0,$722D,$0006,$261B,$261E,$25F0,$25F0
        dc.w    $2622,$25EA,$7234,$0003,$25C0,$26A8,$26A8,$7248,$0002,$25D6,$23DD,$724D,$0002,$25D7,$25D8,$7251
        dc.w    $0002,$25E9,$25EA,$7254,$0003,$2615,$25D0,$2615,$7268,$0002,$25D6,$23DD,$726D,$0002,$25D7,$25D8
        dc.w    $7271,$0002,$25E9,$25EA,$7288,$0002,$25D6,$23DD,$728D,$0002,$25D7,$25D8,$7291,$0002,$25E9,$25EA
        dc.w    $72B4,$0003,$265B,$26C0,$26FE,$72CB,$0203,$1581,$72CE,$0004,$1491,$1492,$14CC,$14CD,$72D4,$0003
        dc.w    $26C1,$26C2,$26FF,$72E9,$0002,$13F7,$1584,$72EB,$0103,$13DD,$72EE,$0004,$149A,$149B,$149A,$14CE
        dc.w    $7309,$0001,$1585,$730A,$0104,$13DD,$730E,$0005,$149A,$149B,$149A,$14CE,$1511,$7314,$0003,$2690
        dc.w    $2689,$2689,$7328,$0002,$1586,$145B,$732A,$0104,$13DD,$732E,$0005,$149A,$149B,$149A,$14CE,$1515
        dc.w    $7334,$0003,$25EF,$25F0,$25F0,$7348,$0001,$1587,$7349,$0105,$13DD,$734E,$0005,$149A,$149B,$149A
        dc.w    $14CE,$1515,$7368,$0001,$1588,$7369,$0105,$13DD,$736E,$0005,$149A,$149B,$149A,$14CE,$1515,$7374
        dc.w    $0003,$241F,$26E8,$2727,$7388,$0001,$1589,$7389,$0105,$13DD,$738E,$0005,$149A,$149B,$149A,$14CE
        dc.w    $1515,$7394,$0003,$26E9,$26EA,$2728,$73A8,$0001,$158A,$73A9,$0105,$13DD,$73AE,$0005,$149A,$149B
        dc.w    $149A,$14CE,$1515,$73B4,$0003,$26EB,$26EC,$2729,$73C8,$0002,$158B,$158C,$73CA,$0104,$13DD,$73CE
        dc.w    $0005,$149A,$149B,$149A,$14CE,$1515,$73E9,$0002,$158D,$158E,$73EB,$0103,$13DD,$73EE,$0005,$149A
        dc.w    $149B,$149A,$14CE,$1530,$740A,$0008,$158F,$1590,$13DD,$13DD,$149A,$149B,$14A2,$14EA,$7414,$0003
        dc.w    $2705,$2706,$272F,$742C,$0004,$1591,$1592,$14AC,$14AD,$7434,$0003,$2707,$2708,$2730,$0000
opening_colours:                        ; for each part: its two shades, the share of the second, the level
        dc.w    $180C,$0000,$4000,$1212,$0000,$2333,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$0077,$4000,$1212,$0000,$2369,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$00D1,$4000,$1212,$0000,$2391,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$0142,$4000,$1212,$0000,$23C4,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$01CB,$4000,$1212,$0000,$2402,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$0269,$4000,$1212,$0000,$2449,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$031C,$4000,$1212,$0000,$2499,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$03E3,$4000,$1212,$0000,$24F3,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$04BE,$4000,$1212,$0000,$2555,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$05AA,$4000,$1212,$0000,$25C0,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$06A8,$4000,$1212,$0000,$2632,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$07B6,$4000,$1212,$0000,$26AC,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$08D4,$4000,$1212,$0000,$272C,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$0A00,$4000,$1212,$0000,$27B3,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$0B3A,$4000,$1212,$0000,$2840,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$0C80,$4000,$1212,$0000,$28D3,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$0DD3,$4000,$1212,$0000,$296C,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$0F30,$4000,$1212,$0000,$2A09,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$1098,$4000,$1212,$0000,$2AAB,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$1208,$4000,$1212,$0000,$2B50,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$1381,$4000,$1212,$0000,$2BFA,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$1501,$4000,$1212,$0000,$2CA7,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$1687,$4000,$1212,$0000,$2D56,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$1813,$4000,$1212,$0000,$2E09,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$19A3,$4000,$1212,$0000,$2EBD,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$1B37,$4000,$1212,$0000,$2F72,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$1CCE,$4000,$1212,$0000,$302A,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$1E67,$4000,$1212,$0000,$30E1,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$2000,$4000,$1212,$0000,$319A,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$2199,$4000,$1212,$0000,$3252,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$2332,$4000,$1212,$0000,$330A,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$24C9,$4000,$1212,$0000,$33C1,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$265D,$4000,$1212,$0000,$3477,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$27ED,$4000,$1212,$0000,$352B,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$2979,$4000,$1212,$0000,$35DD,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$2AFF,$4000,$1212,$0000,$368C,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$2C7F,$4000,$1212,$0000,$3739,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$2DF8,$4000,$1212,$0000,$37E3,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$2F68,$4000,$1212,$0000,$3889,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$30D0,$4000,$1212,$0000,$392A,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$322D,$4000,$1212,$0000,$39C7,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3380,$4000,$1212,$0000,$3A60,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$34C6,$4000,$1212,$0000,$3AF3,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3600,$4000,$1212,$0000,$3B80,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$372C,$4000,$1212,$0000,$3C07,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$384A,$4000,$1212,$0000,$3C88,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3958,$4000,$1212,$0000,$3D01,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3A56,$4000,$1212,$0000,$3D73,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3B42,$4000,$1212,$0000,$3DDE,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3C1D,$4000,$1212,$0000,$3E40,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3CE4,$4000,$1212,$0000,$3E9A,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3D97,$4000,$1212,$0000,$3EEA,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3E35,$4000,$1212,$0000,$3F32,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3EBE,$4000,$1212,$0000,$3F6F,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3F2F,$4000,$1212,$0000,$3FA2,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3F89,$4000,$1212,$0000,$3FCB,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3FCB,$4000,$1212,$0000,$3FE8,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $180C,$3FF2,$4000,$1212,$0000,$3FFA,$0606,$0000,$4000,$2A2A,$0000,$4000
        dc.w    $0C1E,$0000,$4000,$1224,$0000,$4000,$3C06,$0000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$0777,$4000,$1224,$0777,$4000,$3C06,$1000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$0EEF,$4000,$1224,$0EEF,$4000,$3C06,$1000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$1666,$4000,$1224,$1666,$4000,$3C06,$2000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$1666,$4000,$1224,$1666,$4000,$3C06,$3000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$1DDE,$4000,$1224,$1DDE,$4000,$3C06,$3000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$2555,$4000,$1224,$2555,$4000,$3C06,$4000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$2CCD,$4000,$1224,$2CCD,$4000,$3C06,$4000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$1DDE,$4000,$1224,$1DDE,$4000,$3C06,$4000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$1666,$4000,$1224,$1666,$4000,$3C06,$4000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$0EEF,$4000,$1224,$0EEF,$4000,$3C06,$4000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$0777,$4000,$1224,$0777,$4000,$3C06,$4000,$4000,$3636,$0000,$4000
        dc.w    $0C1E,$0000,$4000,$1224,$0000,$4000,$3C06,$4000,$4000,$3636,$0000,$4000
        dc.w    $180C,$0000,$0000,$1212,$0000,$0000,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$0579,$0B85,$1212,$0000,$0000,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$0D96,$1303,$1212,$0000,$0000,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$08FE,$0F16,$1212,$0000,$0000,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$077C,$0DA4,$1212,$0000,$0000,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$06F5,$0D1C,$1212,$0000,$0000,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$06C4,$0CEA,$1212,$0000,$0000,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$06B2,$0CD8,$1212,$0000,$0000,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$13CD,$17AE,$1212,$0000,$0000,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$1DCC,$1E88,$1212,$0000,$0EB8,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$17FC,$1A9B,$1212,$0000,$1969,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$15E6,$1929,$1212,$0000,$157C,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$1524,$18A1,$1212,$0000,$140A,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$14DD,$186F,$1212,$0000,$1382,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$14C3,$185D,$1212,$0000,$1350,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$14B9,$1856,$1212,$0000,$133E,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$24C9,$2333,$1212,$0000,$1337,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$2E95,$2A0D,$1212,$0000,$1EB8,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$2913,$2620,$1212,$0000,$2636,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$26F9,$24AE,$1212,$0000,$2249,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$2630,$2426,$1212,$0000,$20D7,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$25E7,$23F4,$1212,$0000,$204F,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$25CB,$23E2,$1212,$0000,$201D,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$25C1,$23DB,$1212,$0000,$200B,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3486,$2EB8,$1212,$0000,$2004,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3B75,$3592,$1212,$0000,$2B85,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$37C9,$31A5,$1212,$0000,$3303,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$363A,$3033,$1212,$0000,$2F16,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$35A0,$2FAB,$1212,$0000,$2DA4,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3567,$2F79,$1212,$0000,$2D1C,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3552,$2F67,$1212,$0000,$2CEA,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$354A,$2F60,$1212,$0000,$2CD8,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3E35,$399A,$1212,$0000,$2CD1,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$4000,$3FD0,$1212,$0000,$37AE,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3F3D,$3BE3,$1212,$0000,$3E88,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3EA3,$3A71,$1212,$0000,$3A9B,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3E5F,$39E9,$1212,$0000,$3929,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3E45,$39B7,$1212,$0000,$38A1,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3E3B,$39A4,$1212,$0000,$386F,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $180C,$3E37,$399E,$1212,$0000,$385D,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $0C1E,$04CD,$4000,$1212,$0000,$3856,$4206,$0000,$0000,$4206,$0000,$0000
        dc.w    $0C1E,$0F87,$4000,$1224,$036A,$4000,$4206,$0629,$0D71,$4206,$0000,$0000
        dc.w    $0C1E,$05B6,$4000,$1224,$1090,$4000,$4206,$0E91,$17DC,$4206,$0000,$0000
        dc.w    $0C1E,$021A,$4000,$1224,$0618,$4000,$4206,$0BF5,$14EA,$4206,$0000,$0000
        dc.w    $0C1E,$00C6,$4000,$1224,$023E,$4000,$4206,$0B0A,$13D5,$4206,$0000,$0000
        dc.w    $0C1E,$0049,$4000,$1224,$00D3,$4000,$4206,$0AB5,$136F,$4206,$0000,$0000
        dc.w    $0C1E,$001B,$4000,$1224,$004E,$4000,$4206,$0A96,$1349,$4206,$0000,$0000
        dc.w    $0C1E,$000A,$4000,$1224,$001D,$4000,$4206,$0A8B,$133B,$4206,$0000,$0000
        dc.w    $0C1E,$0CCD,$4000,$1224,$000B,$4000,$4206,$0A87,$1336,$4206,$0000,$0000
        dc.w    $0C1E,$0F87,$4000,$1224,$0DA7,$4000,$4206,$159E,$1F0A,$4206,$0000,$0000
        dc.w    $0C1E,$05B6,$4000,$1224,$1090,$4000,$4206,$1F74,$27DC,$4206,$0629,$0D71
        dc.w    $0C1E,$021A,$4000,$1224,$0618,$4000,$4206,$1C09,$24EA,$4206,$0E91,$17DC
        dc.w    $0C1E,$00C6,$4000,$1224,$023E,$4000,$4206,$1ACF,$23D5,$4206,$0BF5,$14EA
        dc.w    $0C1E,$0049,$4000,$1224,$00D3,$4000,$4206,$1A5D,$236F,$4206,$0B0A,$13D5
        dc.w    $0C1E,$001B,$4000,$1224,$004E,$4000,$4206,$1A33,$2349,$4206,$0AB5,$136F
        dc.w    $0C1E,$000A,$4000,$1224,$001D,$4000,$4206,$1A24,$233B,$4206,$0A96,$1349
        dc.w    $0C1E,$0CCD,$4000,$1224,$000B,$4000,$4206,$1A1E,$2336,$4206,$0A8B,$133B
        dc.w    $0C1E,$0F87,$4000,$1224,$0DA7,$4000,$4206,$2854,$2F0A,$4206,$0A87,$1336
        dc.w    $0C1E,$05B6,$4000,$1224,$1090,$4000,$4206,$342F,$37DC,$4206,$159E,$1F0A
        dc.w    $0C1E,$021A,$4000,$1224,$0618,$4000,$4206,$301D,$34EA,$4206,$1F74,$27DC
        dc.w    $0C1E,$00C6,$4000,$1224,$023E,$4000,$4206,$2EA5,$33D5,$4206,$1C09,$24EA
        dc.w    $0C1E,$0049,$4000,$1224,$00D3,$4000,$4206,$2E1B,$336F,$4206,$1ACF,$23D5
        dc.w    $0C1E,$001B,$4000,$1224,$004E,$4000,$4206,$2DE9,$3349,$4206,$1A5D,$236F
        dc.w    $0C1E,$000A,$4000,$1224,$001D,$4000,$4206,$2DD6,$333B,$4206,$1A33,$2349
        dc.w    $0C1E,$0CCD,$4000,$1224,$000B,$4000,$4206,$2DCF,$3336,$4206,$1A24,$233B
        dc.w    $0C1E,$0F87,$4000,$1224,$0DA7,$4000,$4206,$2DCD,$3334,$4206,$1A1E,$2336
        dc.w    $0C1E,$05B6,$4000,$1224,$1090,$4000,$4206,$2DCC,$3334,$4206,$2854,$2F0A
        dc.w    $0C1E,$021A,$4000,$1224,$0618,$4000,$4206,$2DCC,$3333,$4206,$342F,$37DC
        dc.w    $0C1E,$00C6,$4000,$1224,$023E,$4000,$4206,$2DCC,$3333,$4206,$301D,$34EA
        dc.w    $0C1E,$0049,$4000,$1224,$00D3,$4000,$4206,$2DCB,$3333,$4206,$2EA5,$33D5
        dc.w    $0C1E,$001B,$4000,$1224,$004E,$4000,$4206,$2DCB,$3333,$4206,$2E1B,$336F
        dc.w    $0C1E,$000A,$4000,$1224,$001D,$4000,$4206,$2DCB,$3333,$4206,$2DE9,$3349
        dc.w    $0C1E,$0783,$4000,$1224,$000B,$4000,$4206,$34AA,$3833,$4206,$34B4,$383A
        dc.w    $0C1E,$1801,$4000,$1224,$0803,$4000,$4206,$4000,$4000,$4206,$4000,$4000
        dc.w    $0C1E,$2880,$4000,$1224,$199A,$4000,$4206,$4000,$4000,$4206,$4000,$4000
        dc.w    $0C1E,$3000,$4000,$1224,$2B33,$4000,$4206,$4000,$4000,$4206,$4000,$4000
        dc.w    $0C1E,$2C72,$4000,$1224,$3333,$4000,$4206,$0000,$0000,$062A,$0000,$4000
        dc.w    $0C1E,$238E,$4000,$1224,$2F68,$4000,$4206,$0000,$0000,$062A,$0000,$4000
        dc.w    $0C1E,$1800,$4000,$1224,$25ED,$4000,$4206,$00C2,$0354,$062A,$0000,$4000
        dc.w    $0C1E,$0C72,$4000,$1224,$199A,$4000,$4206,$04BA,$0B44,$062A,$0000,$4000
        dc.w    $0C1E,$038E,$4000,$1224,$0D46,$4000,$4206,$0BCE,$14BC,$062A,$0000,$4000
        dc.w    $180C,$4000,$4000,$1224,$03CB,$4000,$4206,$1331,$1CAC,$062A,$0000,$4000
        dc.w    $180C,$4000,$4000,$1212,$0000,$4000,$4206,$16A1,$2000,$062A,$0000,$4000
        dc.w    $180C,$4000,$4000,$1212,$0000,$4000,$4206,$1A3F,$2354,$062A,$0000,$4000
        dc.w    $180C,$4000,$4000,$1212,$0000,$4000,$4206,$2392,$2B44,$062A,$0000,$4000
        dc.w    $180C,$4000,$4000,$1212,$0000,$4000,$4206,$2FDF,$34BC,$062A,$0000,$4000
        dc.w    $180C,$4000,$4000,$1212,$0000,$4000,$4206,$3B13,$3CAC,$062A,$0000,$4000
        dc.w    $180C,$4000,$4000,$1212,$0000,$4000,$4206,$4000,$4000,$062A,$0000,$4000
        dc.w    $0C1E,$0495,$4000,$1212,$0000,$4000,$4206,$4000,$4000,$062A,$0000,$4000
        dc.w    $0C1E,$1095,$4000,$1212,$0000,$4000,$4206,$4000,$4000,$062A,$0000,$4000
        dc.w    $0C1E,$1F6B,$4000,$1224,$04E4,$4000,$4206,$4000,$4000,$062A,$0000,$4000
        dc.w    $0C1E,$2B6B,$4000,$1224,$11B0,$4000,$4206,$4000,$4000,$062A,$0495,$4000
        dc.w    $0C1E,$3000,$4000,$1224,$2183,$4000,$4206,$4000,$4000,$062A,$1095,$4000
        dc.w    $0C1E,$2B6B,$4000,$1224,$2E50,$4000,$4206,$4000,$4000,$062A,$1F6B,$4000
        dc.w    $0C1E,$1F6B,$4000,$1224,$3333,$4000,$4206,$4000,$4000,$062A,$2B6B,$4000
        dc.w    $0C1E,$1095,$4000,$1224,$2E50,$4000,$4206,$4000,$4000,$062A,$3000,$4000
        dc.w    $0C1E,$0495,$4000,$1224,$2183,$4000,$4206,$4000,$4000,$062A,$2B6B,$4000
        dc.w    $180C,$4000,$4000,$1224,$11B0,$4000,$4206,$4000,$4000,$062A,$1F6B,$4000
        dc.w    $180C,$4000,$4000,$1224,$04E4,$4000,$4206,$4000,$4000,$062A,$1095,$4000
        dc.w    $180C,$4000,$4000,$1212,$0000,$4000,$4206,$4000,$4000,$062A,$0495,$4000
opening_moods:                          ; red, green, blue of each shade; 1,024 for a step of 31
        dc.w    $0400,$0400,$0C00,$7C00,$7C00,$7C00,$16DB,$4129,$7C00,$09BA,$26E7,$6AFB,$09BA,$26E7,$6AFB,$48F1
        dc.w    $6141,$7C00,$16DB,$4129,$7C00,$2EAF,$53A4,$7C00,$5596,$6810,$7C00,$5596,$6810,$7C00,$5C64,$63B0
        dc.w    $7246,$220A,$3F37,$7C00
        dc.w    $0400,$0800,$0400,$7C00,$7C00,$7C00,$3C4C,$5CE1,$1C34,$23FC,$431B,$1089,$2F94,$49B3,$16BC,$5CA7
        dc.w    $6CAF,$4CDC,$3530,$4E3A,$258A,$4C92,$64D4,$34AC,$6285,$6F8D,$55AE,$7C00,$7C00,$7C00,$655C,$661E
        dc.w    $655C,$477F,$493F,$477F
        dc.w    $0000,$0000,$0000,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$4414,$4414,$4414,$5FFC,$5FFC,$5FFC,$7C00
        dc.w    $7C00,$7C00,$4F02,$4F02,$4F02,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$649B,$649B
        dc.w    $649B,$45BF,$45BF,$45BF
        dc.w    $0400,$0000,$0C00,$7C00,$7C00,$7C00,$7C00,$1DAA,$4AE3,$0BAC,$6141,$70D1,$60E3,$16F6,$3CAD,$7C00
        dc.w    $4D94,$63D5,$21A0,$667C,$7300,$7C00,$35C2,$576E,$7C00,$5644,$685B,$7C00,$7C00,$7C00,$655C,$649B
        dc.w    $66DF,$477F,$45BF,$4AFF
        dc.w    $7400,$7000,$6C00,$0BAC,$0BAC,$0F90,$6909,$1373,$0F90,$5596,$0D9E,$0D9E,$6B83,$285D,$2472,$6E9B
        dc.w    $4275,$3E83,$5B88,$20D9,$2010,$6BD6,$2B17,$272C,$6F9D,$4AFB,$4706,$0BAC,$0BAC,$0F90,$1F5A,$1E99
        dc.w    $2100,$3951,$3791,$3802
        dc.w    $0400,$0400,$0000,$7899,$72C3,$6525,$70D1,$53A4,$1757,$51B2,$3485,$09BA,$583B,$41A5,$1211,$74C4
        dc.w    $6372,$3EDC,$594C,$40AF,$1B98,$72CE,$5B97,$2B37,$757C,$6650,$4606,$7899,$72C3,$6525,$6299,$5DDD
        dc.w    $5210,$4595,$424D,$38E4
        dc.w    $5000,$5C00,$1C00,$0BAC,$1B3B,$0BAC,$1565,$2CBD,$1565,$24F5,$3C4C,$1949,$22A3,$376B,$16E3,$3329
        dc.w    $44BE,$18C0,$2D5F,$427F,$19D1,$245D,$38CF,$1715,$388F,$4918,$195C,$0BAC,$1B3B,$0BAC,$1890,$2773
        dc.w    $0EC0,$2991,$3792,$12D1
        dc.w    $0400,$1000,$1400,$7C00,$6EDF,$6333,$7C00,$3485,$26E7,$0D9E,$49EA,$4414,$60E3,$2C44,$22A2,$7C00
        dc.w    $5228,$4587,$2331,$5123,$4A29,$7C00,$436C,$364E,$7C00,$5788,$4B15,$7C00,$6EDF,$6333,$655C,$5CF9
        dc.w    $5442,$477F,$455D,$408C
        dc.w    $0800,$2000,$5000,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$4222,$5788,$7C00,$61CA,$6737,$720F,$7C00
        dc.w    $7C00,$7C00,$4D72,$5EA8,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$7C00,$661E,$6AA5
        dc.w    $73B3,$493F,$53BF,$68C0
        dc.w    $7800,$6000,$1800,$0BAC,$09BA,$07C8,$6CED,$1949,$1182,$0BAC,$09BA,$07C8,$6F6D,$2944,$12F9,$728D
        dc.w    $3D34,$14CE,$20D8,$1A97,$0AF3,$6FC1,$2B59,$132A,$7392,$43B7,$1567,$0BAC,$09BA,$07C8,$201C,$1A00
        dc.w    $0AD7,$3B12,$2F79,$0EE1
