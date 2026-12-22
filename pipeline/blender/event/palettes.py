"""Flat colours of stands 1 to 3. Each stand draws all of its matte and satin pieces with one palette texture, so with one draw call."""
PALETTES = {
    "s01": dict(white="#ece9f4", black="#101016", grey="#4a4a55", violet="#7a4cf0", frontal="#d9564e", parietal="#e6a92f", temporal="#2ba391",
                occipital="#7c5cf5", cerebellum="#ef8d3b", stem="#d9cbbd", inner="#d98c93", deep="#24164f", lilac="#c9b8ff", stone="#928d8a"),
    "s02": dict(white="#eeece6", black="#101312", grey="#55595a", silver="#b9bec0", fur="#c98f55", cream="#ecd9ba", nose="#1c1715", green="#1fa653",
                heart="#c22b34", lung="#e79a9b", liver="#7d2f27", stomach="#e3b27a", kidney="#a8433c", gut="#e6a68f", spleen="#6d2740", bone="#efe5cf",
                navy="#22304a", gel="#4aa8e0", shell="#dfe4e6", cut="#b5564e", pink="#d77d7b", eye="#2a150b", forest="#0f4a2e", collar="#1a8f49", amber="#e8a33a"),
    "s03": dict(white="#f0f2f2", black="#0f1214", grey="#4d555a", silver="#c0c6c9", skin="#c98d6b", cyan="#0fa9c4", navy="#16324a", red="#c9252d",
                heart="#b8323a", vessel="#d6544f", yellow="#f2c033", glass="#bfe9f2", strip="#e8eef0", purple="#7d4bb0", ocean="#0a3f52", green="#3aa76d", gold="#d9a531",
                orange="#ef7d3a", teal="#0b6f82", pale="#dcebee", pink="#e59aa0"),
}
# Groove -> body -> crest, 32 px bands in the lower right quarter of the same picture: folds painted by exposure (`s` of the npz).
RAMPS = {
    "s01": dict(frontal=("#21070e", "#8d322d", "#a1544c"), parietal=("#2d1803", "#956716", "#aa8439"), temporal=("#021b1f", "#16675b", "#3d887a"),
                occipital=("#110734", "#4c34a1", "#6f5eb0"), cerebellum=("#2d0f04", "#9c581f", "#b07747"), stem=("#4d413b", "#9c9288", "#aaa39c"),
                inner=("#270c15", "#884950", "#9c676b")),
    "s03": dict(heart=("#4a0a12", "#a92a30", "#cf5650"), vessel=("#6e0f14", "#d23f3a", "#ef7a6c"), vein=("#12244f", "#3a62a8", "#7398d0")),
}
