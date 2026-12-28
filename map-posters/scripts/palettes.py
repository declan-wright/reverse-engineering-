"""Five colourways. land/paper = ground, hi/lo = lit and shaded side of the relief.
stream (optional) = rivers and canals drawn as lines, where the shore colour would read as a road."""
PAL = {
 'limewash': dict(name='Limewash', paper='#efe7da', land='#e9dfcf', hi='#fbf6ec', lo='#c3b39b', green='#ded3bd', bld='#d3c4ad',
    water='#c3b299', ripple='#eadfcc', shore='#a08c70', major='#4c3a2c', minor='#806a55', fine='#b09d86', rail='#8a7560', ink='#3f3025', ink2='#7a6654'),
 'terracotta': dict(name='Terracotta', paper='#a9563d', land='#ab5940', hi='#cf8461', lo='#86402b', green='#9d4e36', bld='#bd6f52',
    water='#7f3826', ripple='#bd6f50', shore='#6d2e1f', major='#f7e6d1', minor='#e3b393', fine='#cd8a67', rail='#e3b393', ink='#f7e6d1', ink2='#edc7aa'),
 'olive': dict(name='Olive grove', paper='#5a583d', land='#5f5d41', hi='#96916a', lo='#3f3e29', green='#535238', bld='#6e6b4c',
    water='#3b3c2a', ripple='#77755a', shore='#33341f', major='#efe3c6', minor='#bfb48e', fine='#8f8a67', rail='#bfb48e', ink='#efe3c6', ink2='#c9bf9c'),
 'walnut': dict(name='Walnut', paper='#2e231c', land='#3d2f26', hi='#78603f', lo='#241a14', green='#46372b', bld='#56432f',
    water='#1a120e', ripple='#7d6042', shore='#8a6a47', stream='#1a120e', major='#e6c08e', minor='#a37d55', fine='#6b5239', rail='#a37d55', ink='#ecd2ab', ink2='#b3906a'),
 'tidewater': dict(name='Tidewater', paper='#eee4d3', land='#e8dcc7', hi='#f9f2e4', lo='#c2b092', green='#d9cfb2', bld='#d2bf9f',
    water='#3d5a5e', ripple='#a5b0a4', shore='#2c464a', major='#3a3230', minor='#8a7763', fine='#b3a088', rail='#8a7763', ink='#2c464a', ink2='#6f6a5c'),
}
