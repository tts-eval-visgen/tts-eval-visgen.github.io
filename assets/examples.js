window.EXAMPLES = [
 {
  "slug": "chairs",
  "prompt": "The image shows three blue, heart-shaped, glass-textured chairs on top of a table.",
  "tag": "complex",
  "budgets": {
   "4": {
    "plan": [
     "Create a clear scene of a table with three chairs placed on top of it; make each chair distinctly heart-shaped, blue, and made of transparent glass-textured material."
    ],
    "P": [
     {
      "src": "assets/examples/chairs/B04/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       0,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B04/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       5,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B04/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       5,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B04/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       0,
       5
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/chairs/B04/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       0,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B04/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       0,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B04/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       0,
       5
      ],
      "note": "Transform the three visible glass objects into three blue, heart-shaped, glass-textured chairs while keeping them on the table and preserving the realistic lighting and overall composition. Make each chair clearly readable as a chair with a heart-shaped backrest and seat, glossy translucent blue glass material, and ensure all three chairs are visible."
     },
     {
      "src": "assets/examples/chairs/B04/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       3,
       5
      ],
      "note": "Keep the same table and the three object positions, but reshape each blue glass object into a clearly recognizable chair: give each one a visible seat, four small legs, and a heart-shaped backrest made of the same glossy translucent blue glass. Preserve the realistic lighting and make sure all three chairs remain fully visible on top of the table."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/chairs/B04/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        5,
        5
       ],
       "note": "Plan step 1 of 1: Create a clear scene of a table with three chairs placed on top of it; make each chair distinctly heart-shaped, blue, and made of transparent glass-textured material."
      },
      {
       "src": "assets/examples/chairs/B04/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        5,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/chairs/B04/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        5,
        5
       ],
       "note": "Plan step 1 of 1: Create a clear scene of a table with three chairs placed on top of it; make each chair distinctly heart-shaped, blue, and made of transparent glass-textured material."
      },
      {
       "src": "assets/examples/chairs/B04/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        5,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 1,
     "IR": 3,
     "H": [
      0,
      0
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/chairs/B04/final_p.jpg",
      "judge": [
       0,
       5
      ]
     },
     "IR": {
      "src": "assets/examples/chairs/B04/final_ir.jpg",
      "judge": [
       5,
       5
      ]
     },
     "H": {
      "src": "assets/examples/chairs/B04/final_h.jpg",
      "judge": [
       5,
       5
      ]
     }
    },
    "questions": [
     "Are there three chairs in the image?",
     "Are the chairs blue?",
     "Are the chairs heart-shaped?",
     "Do the chairs have a glass texture?",
     "Are the chairs on top of a table?"
    ],
    "answers": {
     "P": [
      0,
      0,
      0,
      0,
      0
     ],
     "IR": [
      1,
      1,
      1,
      1,
      1
     ],
     "H": [
      1,
      1,
      1,
      1,
      1
     ]
    }
   },
   "16": {
    "plan": [
     "Create a simple scene with a visible tabletop occupying the lower half of the frame, and place exactly three clearly readable chair forms standing on top of the table, spaced evenly and leaving room to refine their design later.",
     "Refine all three chairs into matching heart-shaped designs with transparent glass texture and a clear blue tint, keeping them on top of the table and fully visible."
    ],
    "P": [
     {
      "src": "assets/examples/chairs/B16/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       5,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       5,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p04.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p05.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p06.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p07.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p08.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       5,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p09.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       5,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p10.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p11.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       5,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p12.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p13.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       5,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p14.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       5,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/p15.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       5
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/chairs/B16/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       0,
       5
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chairs/B16/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       5,
       5
      ],
      "note": "Replace the single blue glass bowl with three blue, heart-shaped chairs made of transparent glass, arranged together on top of the table. Keep the tabletop scene and add all three chairs clearly visible."
     },
     {
      "src": "assets/examples/chairs/B16/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       5,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       5,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i04.jpg",
      "kind": "edit",
      "round": 5,
      "verifier": [
       4,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i05.jpg",
      "kind": "edit",
      "round": 6,
      "verifier": [
       5,
       5
      ],
      "note": "In-place refine the three blue transparent glass chairs so their silhouettes are clearly heart-shaped, while preserving their current positions on the table, blue color, and glass texture."
     },
     {
      "src": "assets/examples/chairs/B16/i06.jpg",
      "kind": "edit",
      "round": 7,
      "verifier": [
       5,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i07.jpg",
      "kind": "edit",
      "round": 8,
      "verifier": [
       5,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i08.jpg",
      "kind": "edit",
      "round": 9,
      "verifier": [
       5,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i09.jpg",
      "kind": "edit",
      "round": 10,
      "verifier": [
       5,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i10.jpg",
      "kind": "edit",
      "round": 11,
      "verifier": [
       4,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i11.jpg",
      "kind": "edit",
      "round": 12,
      "verifier": [
       5,
       5
      ],
      "note": "Edit the scene so there are exactly three blue, heart-shaped, glass-textured chairs on the table. Remove the extra rear-right/duplicate chair while preserving the existing three chairs, their blue transparent glass look, the tabletop, lighting, and background."
     },
     {
      "src": "assets/examples/chairs/B16/i12.jpg",
      "kind": "edit",
      "round": 13,
      "verifier": [
       5,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i13.jpg",
      "kind": "edit",
      "round": 14,
      "verifier": [
       5,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i14.jpg",
      "kind": "edit",
      "round": 15,
      "verifier": [
       4,
       5
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chairs/B16/i15.jpg",
      "kind": "edit",
      "round": 16,
      "verifier": [
       4,
       5
      ],
      "note": "Refine the three existing blue glass chairs in place so each silhouette is clearly heart-shaped, with the heart outline visible from this angle, while preserving their current positions on the table, transparent glass texture, blue color, lighting, and background."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/chairs/B16/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        5,
        5
       ],
       "note": "Plan step 1 of 2: Create a simple scene with a visible tabletop occupying the lower half of the frame, and place exactly three clearly readable chair forms standing on top of the table, spaced evenly and leaving room to refine their design later."
      },
      {
       "src": "assets/examples/chairs/B16/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        5,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chairs/B16/h0_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        0,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chairs/B16/h0_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        5,
        5
       ],
       "note": "In place, transform the three blue glass objects into three clearly readable heart-shaped chairs while keeping their positions evenly spaced on top of the table. Make each object look like a chair with a distinct heart-shaped backrest/seat silhouette and subtle chair support, preserve the blue translucent glass texture, and keep the tabletop and overall composition unchanged."
      },
      {
       "src": "assets/examples/chairs/B16/h0_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        5,
        5
       ],
       "note": "Plan step 2 of 2: Refine all three chairs into matching heart-shaped designs with transparent glass texture and a clear blue tint, keeping them on top of the table and fully visible."
      },
      {
       "src": "assets/examples/chairs/B16/h0_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        5,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chairs/B16/h0_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        5,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chairs/B16/h0_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        5,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/chairs/B16/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        5,
        5
       ],
       "note": "Plan step 1 of 2: Create a simple scene with a visible tabletop occupying the lower half of the frame, and place exactly three clearly readable chair forms standing on top of the table, spaced evenly and leaving room to refine their design later."
      },
      {
       "src": "assets/examples/chairs/B16/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        5,
        5
       ],
       "note": "Refine the three chairs in place so they read more clearly as glass-textured, heart-shaped chairs: sharpen the heart outlines, make the transparent blue material a bit more consistent and glossy, and clean up the chair legs and seats while preserving the same table, spacing, and overall composition."
      },
      {
       "src": "assets/examples/chairs/B16/h1_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        4,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chairs/B16/h1_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        4,
        5
       ],
       "note": "Keep the three blue, heart-shaped, glass-textured chairs unchanged, but clearly place them on top of a visible table: strengthen the tabletop under all three chairs, make the table surface and edges unmistakable, and ensure the chair legs are resting on that table rather than directly on the floor. Preserve the same composition, spacing, and lighting."
      },
      {
       "src": "assets/examples/chairs/B16/h1_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        5,
        5
       ],
       "note": "Plan step 2 of 2: Refine all three chairs into matching heart-shaped designs with transparent glass texture and a clear blue tint, keeping them on top of the table and fully visible."
      },
      {
       "src": "assets/examples/chairs/B16/h1_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        5,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chairs/B16/h1_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        5,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chairs/B16/h1_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        5,
        5
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 1,
     "IR": 1,
     "H": [
      0,
      4
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/chairs/B16/final_p.jpg",
      "judge": [
       0,
       5
      ]
     },
     "IR": {
      "src": "assets/examples/chairs/B16/final_ir.jpg",
      "judge": [
       4,
       5
      ]
     },
     "H": {
      "src": "assets/examples/chairs/B16/final_h.jpg",
      "judge": [
       5,
       5
      ]
     }
    },
    "questions": [
     "Are there three chairs in the image?",
     "Are the chairs blue?",
     "Are the chairs heart-shaped?",
     "Do the chairs have a glass texture?",
     "Are the chairs on top of a table?"
    ],
    "answers": {
     "P": [
      0,
      0,
      0,
      0,
      0
     ],
     "IR": [
      1,
      1,
      0,
      1,
      1
     ],
     "H": [
      1,
      1,
      1,
      1,
      1
     ]
    }
   }
  }
 },
 {
  "slug": "horse",
  "prompt": "A tiny pink horse stands next to a tree.",
  "tag": "medium",
  "budgets": {
   "4": {
    "plan": [
     "Draw a simple scene with a tiny pink horse standing beside a tree, both fully visible with clear spacing and no other distracting elements."
    ],
    "P": [
     {
      "src": "assets/examples/horse/B04/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B04/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B04/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B04/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/horse/B04/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B04/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       4,
       4
      ],
      "note": "Keep the horse standing next to the tree, but make the horse much smaller so it is clearly tiny, and recolor its coat a vivid pink while preserving the rest of the scene."
     },
     {
      "src": "assets/examples/horse/B04/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B04/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/horse/B04/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 1: Draw a simple scene with a tiny pink horse standing beside a tree, both fully visible with clear spacing and no other distracting elements."
      },
      {
       "src": "assets/examples/horse/B04/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/horse/B04/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 1: Draw a simple scene with a tiny pink horse standing beside a tree, both fully visible with clear spacing and no other distracting elements."
      },
      {
       "src": "assets/examples/horse/B04/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        3,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 0,
     "IR": 1,
     "H": [
      0,
      0
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/horse/B04/final_p.jpg",
      "judge": [
       2,
       4
      ]
     },
     "IR": {
      "src": "assets/examples/horse/B04/final_ir.jpg",
      "judge": [
       4,
       4
      ]
     },
     "H": {
      "src": "assets/examples/horse/B04/final_h.jpg",
      "judge": [
       4,
       4
      ]
     }
    },
    "questions": [
     "Is there a horse in the image?",
     "Is the horse pink?",
     "Is the horse tiny?",
     "Is the horse standing next to a tree?"
    ],
    "answers": {
     "P": [
      1,
      0,
      0,
      1
     ],
     "IR": [
      1,
      1,
      1,
      1
     ],
     "H": [
      1,
      1,
      1,
      1
     ]
    }
   },
   "16": {
    "plan": [
     "Draw a simple tree on the right and, beside it on the left, a clearly tiny standing horse shape; keep the horse uncolored/neutral for now.",
     "Color the tiny horse pink while keeping it standing next to the tree."
    ],
    "P": [
     {
      "src": "assets/examples/horse/B16/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p04.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p05.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p06.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p07.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p08.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p09.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p10.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p11.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p12.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p13.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p14.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/p15.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       4
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/horse/B16/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       3,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/horse/B16/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       3,
       4
      ],
      "note": "Make the pink horse much smaller so it clearly reads as tiny next to the tree, while keeping it standing beside the same tree and preserving the current pose, color, and background."
     },
     {
      "src": "assets/examples/horse/B16/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       4,
       4
      ],
      "note": "Recolor the horse to a clear pink while preserving its tiny size, exact pose, position beside the same tree, and the existing forest background; keep natural lighting and realistic shading so it still looks like the same horse, just pink."
     },
     {
      "src": "assets/examples/horse/B16/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i04.jpg",
      "kind": "edit",
      "round": 5,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i05.jpg",
      "kind": "edit",
      "round": 6,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i06.jpg",
      "kind": "edit",
      "round": 7,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i07.jpg",
      "kind": "edit",
      "round": 8,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i08.jpg",
      "kind": "edit",
      "round": 9,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i09.jpg",
      "kind": "edit",
      "round": 10,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i10.jpg",
      "kind": "edit",
      "round": 11,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i11.jpg",
      "kind": "edit",
      "round": 12,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i12.jpg",
      "kind": "edit",
      "round": 13,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i13.jpg",
      "kind": "edit",
      "round": 14,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i14.jpg",
      "kind": "edit",
      "round": 15,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/horse/B16/i15.jpg",
      "kind": "edit",
      "round": 16,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/horse/B16/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 2: Draw a simple tree on the right and, beside it on the left, a clearly tiny standing horse shape; keep the horse uncolored/neutral for now."
      },
      {
       "src": "assets/examples/horse/B16/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "Keep the tree on the right unchanged, but remove the larger adult horse entirely so only one tiny horse remains. Make that remaining horse clearly pink, standing, and positioned right next to the tree on the left side."
      },
      {
       "src": "assets/examples/horse/B16/h0_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/horse/B16/h0_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/horse/B16/h0_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 2 of 2: Color the tiny horse pink while keeping it standing next to the tree."
      },
      {
       "src": "assets/examples/horse/B16/h0_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/horse/B16/h0_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/horse/B16/h0_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/horse/B16/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        3,
        4
       ],
       "note": "Plan step 1 of 2: Draw a simple tree on the right and, beside it on the left, a clearly tiny standing horse shape; keep the horse uncolored/neutral for now."
      },
      {
       "src": "assets/examples/horse/B16/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "Shrink the pink horse dramatically so it becomes a clearly tiny pink horse standing right next to the tree on the right; keep it upright and pink, and remove or fade the extra tan horse on the left so the scene shows only the tiny pink horse by the tree."
      },
      {
       "src": "assets/examples/horse/B16/h1_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        4,
        4
       ],
       "note": "Remove the larger pink horse and keep only the tiny pink horse standing next to the tree on the right; preserve the tree and the rest of the sketch-style background."
      },
      {
       "src": "assets/examples/horse/B16/h1_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/horse/B16/h1_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 2 of 2: Color the tiny horse pink while keeping it standing next to the tree."
      },
      {
       "src": "assets/examples/horse/B16/h1_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/horse/B16/h1_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/horse/B16/h1_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 5,
     "IR": 2,
     "H": [
      0,
      4
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/horse/B16/final_p.jpg",
      "judge": [
       2,
       4
      ]
     },
     "IR": {
      "src": "assets/examples/horse/B16/final_ir.jpg",
      "judge": [
       4,
       4
      ]
     },
     "H": {
      "src": "assets/examples/horse/B16/final_h.jpg",
      "judge": [
       4,
       4
      ]
     }
    },
    "questions": [
     "Is there a horse in the image?",
     "Is the horse pink?",
     "Is the horse tiny?",
     "Is the horse standing next to a tree?"
    ],
    "answers": {
     "P": [
      1,
      0,
      0,
      1
     ],
     "IR": [
      1,
      1,
      1,
      1
     ],
     "H": [
      1,
      1,
      1,
      1
     ]
    }
   }
  }
 },
 {
  "slug": "elephant",
  "prompt": "A tiny elephant is positioned to the left of a tiny white broccoli.",
  "tag": "complex",
  "budgets": {
   "4": {
    "plan": [
     "Create a simple scene with a tiny elephant on the left and a tiny white broccoli on the right, clearly separated so the elephant is visibly positioned to the left of the broccoli."
    ],
    "P": [
     {
      "src": "assets/examples/elephant/B04/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B04/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B04/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B04/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       3
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/elephant/B04/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B04/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       3,
       3
      ],
      "note": "Recolor the broccoli on the right so it looks like a tiny white broccoli (white/cream florets and stalk), while keeping the elephant unchanged and preserving the same positions and scale."
     },
     {
      "src": "assets/examples/elephant/B04/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       1,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B04/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       3,
       3
      ],
      "note": "Replace the small green plant on the right side with a tiny white broccoli (white/cream florets with a pale stalk), keeping the tiny elephant unchanged and ensuring the broccoli is clearly to the right of the elephant at the same small scale."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/elephant/B04/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        3,
        3
       ],
       "note": "Plan step 1 of 1: Create a simple scene with a tiny elephant on the left and a tiny white broccoli on the right, clearly separated so the elephant is visibly positioned to the left of the broccoli."
      },
      {
       "src": "assets/examples/elephant/B04/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/elephant/B04/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        3,
        3
       ],
       "note": "Plan step 1 of 1: Create a simple scene with a tiny elephant on the left and a tiny white broccoli on the right, clearly separated so the elephant is visibly positioned to the left of the broccoli."
      },
      {
       "src": "assets/examples/elephant/B04/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 0,
     "IR": 1,
     "H": [
      0,
      0
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/elephant/B04/final_p.jpg",
      "judge": [
       1,
       3
      ]
     },
     "IR": {
      "src": "assets/examples/elephant/B04/final_ir.jpg",
      "judge": [
       3,
       3
      ]
     },
     "H": {
      "src": "assets/examples/elephant/B04/final_h.jpg",
      "judge": [
       3,
       3
      ]
     }
    },
    "questions": [
     "Is there a tiny elephant in the image?",
     "Is there a tiny white broccoli in the image?",
     "Is the tiny elephant positioned to the left of the tiny white broccoli?"
    ],
    "answers": {
     "P": [
      1,
      0,
      0
     ],
     "IR": [
      1,
      1,
      1
     ],
     "H": [
      1,
      1,
      1
     ]
    }
   },
   "16": {
    "plan": [
     "Place a tiny elephant on the left side of the image, leaving clear space on the right for another small object.",
     "Add a tiny white broccoli to the right of the elephant, keeping both objects visible and small so the elephant is clearly positioned to the left of the broccoli."
    ],
    "P": [
     {
      "src": "assets/examples/elephant/B16/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p04.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p05.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p06.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p07.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p08.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p09.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p10.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p11.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p12.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p13.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p14.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/p15.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/elephant/B16/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       3
      ],
      "note": ""
     },
     {
      "src": "assets/examples/elephant/B16/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       3,
       3
      ],
      "note": "Recolor the broccoli on the right so it looks like tiny white broccoli/cauliflower: make the florets pale white/cream while keeping its size, shape, and position unchanged next to the elephant."
     },
     {
      "src": "assets/examples/elephant/B16/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i04.jpg",
      "kind": "edit",
      "round": 5,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i05.jpg",
      "kind": "edit",
      "round": 6,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i06.jpg",
      "kind": "edit",
      "round": 7,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i07.jpg",
      "kind": "edit",
      "round": 8,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i08.jpg",
      "kind": "edit",
      "round": 9,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i09.jpg",
      "kind": "edit",
      "round": 10,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i10.jpg",
      "kind": "edit",
      "round": 11,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i11.jpg",
      "kind": "edit",
      "round": 12,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i12.jpg",
      "kind": "edit",
      "round": 13,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i13.jpg",
      "kind": "edit",
      "round": 14,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i14.jpg",
      "kind": "edit",
      "round": 15,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/elephant/B16/i15.jpg",
      "kind": "edit",
      "round": 16,
      "verifier": [
       3,
       3
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/elephant/B16/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        3,
        3
       ],
       "note": "Plan step 1 of 2: Place a tiny elephant on the left side of the image, leaving clear space on the right for another small object."
      },
      {
       "src": "assets/examples/elephant/B16/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        1,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/elephant/B16/h0_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        3,
        3
       ],
       "note": "Keep the tiny elephant unchanged on the left. Replace the cauliflower-like vegetable on the right with a clearly tiny white broccoli: a small white broccoli floret with a short green stem, positioned clearly to the right of the elephant with a bit of separation so the left-right relationship is unmistakable."
      },
      {
       "src": "assets/examples/elephant/B16/h0_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/elephant/B16/h0_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        3,
        3
       ],
       "note": "Plan step 2 of 2: Add a tiny white broccoli to the right of the elephant, keeping both objects visible and small so the elephant is clearly positioned to the left of the broccoli."
      },
      {
       "src": "assets/examples/elephant/B16/h0_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/elephant/B16/h0_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/elephant/B16/h0_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/elephant/B16/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        1,
        3
       ],
       "note": "Plan step 1 of 2: Place a tiny elephant on the left side of the image, leaving clear space on the right for another small object."
      },
      {
       "src": "assets/examples/elephant/B16/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        2,
        3
       ],
       "note": "Keep the tiny elephant on the left unchanged, but remove the broccoli from on top of its head and place a tiny white broccoli in the open space on the right side of the image, clearly to the right of the elephant."
      },
      {
       "src": "assets/examples/elephant/B16/h1_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        3,
        3
       ],
       "note": "Keep the tiny elephant on the left unchanged. On the right, edit the broccoli so it is clearly a tiny white broccoli: remove the green color and make the florets and stalk white/off-white, while preserving its current position to the right of the elephant."
      },
      {
       "src": "assets/examples/elephant/B16/h1_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/elephant/B16/h1_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        3,
        3
       ],
       "note": "Plan step 2 of 2: Add a tiny white broccoli to the right of the elephant, keeping both objects visible and small so the elephant is clearly positioned to the left of the broccoli."
      },
      {
       "src": "assets/examples/elephant/B16/h1_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/elephant/B16/h1_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/elephant/B16/h1_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        3,
        3
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 0,
     "IR": 1,
     "H": [
      0,
      4
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/elephant/B16/final_p.jpg",
      "judge": [
       1,
       3
      ]
     },
     "IR": {
      "src": "assets/examples/elephant/B16/final_ir.jpg",
      "judge": [
       3,
       3
      ]
     },
     "H": {
      "src": "assets/examples/elephant/B16/final_h.jpg",
      "judge": [
       3,
       3
      ]
     }
    },
    "questions": [
     "Is there a tiny elephant in the image?",
     "Is there a tiny white broccoli in the image?",
     "Is the tiny elephant positioned to the left of the tiny white broccoli?"
    ],
    "answers": {
     "P": [
      1,
      0,
      0
     ],
     "IR": [
      1,
      1,
      1
     ],
     "H": [
      1,
      1,
      1
     ]
    }
   }
  }
 },
 {
  "slug": "four-chairs",
  "prompt": "The image shows four chairs in the foreground, and a tiny orange elephant positioned behind them.",
  "tag": "complex",
  "budgets": {
   "4": {
    "plan": [
     "Create the full scene: four chairs across the foreground, with a tiny orange elephant positioned behind the chairs and visible in the background."
    ],
    "P": [
     {
      "src": "assets/examples/four-chairs/B04/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B04/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B04/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B04/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/four-chairs/B04/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B04/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       2,
       2
      ],
      "note": "Keep the four chairs unchanged. Move the tiny orange elephant so it is behind the chairs, visible between/behind the chair backs rather than sitting on the seat. Make it small and partially occluded by the chairs."
     },
     {
      "src": "assets/examples/four-chairs/B04/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B04/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/four-chairs/B04/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        2,
        2
       ],
       "note": "Plan step 1 of 1: Create the full scene: four chairs across the foreground, with a tiny orange elephant positioned behind the chairs and visible in the background."
      },
      {
       "src": "assets/examples/four-chairs/B04/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/four-chairs/B04/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        1,
        2
       ],
       "note": "Plan step 1 of 1: Create the full scene: four chairs across the foreground, with a tiny orange elephant positioned behind the chairs and visible in the background."
      },
      {
       "src": "assets/examples/four-chairs/B04/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        2,
        2
       ],
       "note": "Keep the four foreground chairs unchanged. Make the orange elephant behind the chairs much smaller\u2014tiny relative to the chairs\u2014so it sits clearly in the background and is fully visible behind the chair backs."
      }
     ]
    ],
    "best": {
     "P": 1,
     "IR": 1,
     "H": [
      0,
      0
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/four-chairs/B04/final_p.jpg",
      "judge": [
       0,
       2
      ]
     },
     "IR": {
      "src": "assets/examples/four-chairs/B04/final_ir.jpg",
      "judge": [
       2,
       2
      ]
     },
     "H": {
      "src": "assets/examples/four-chairs/B04/final_h.jpg",
      "judge": [
       1,
       2
      ]
     }
    },
    "questions": [
     "Are there four chairs in the foreground?",
     "Is there a tiny orange elephant behind the chairs?"
    ],
    "answers": {
     "P": [
      0,
      0
     ],
     "IR": [
      1,
      1
     ],
     "H": [
      1,
      0
     ]
    }
   },
   "16": {
    "plan": [
     "Compose the foreground with exactly four clearly visible chairs across the lower front of the scene, leaving open space behind them for a later small subject.",
     "Add a tiny orange elephant positioned behind the row of chairs, visible in the background while keeping the four foreground chairs unchanged."
    ],
    "P": [
     {
      "src": "assets/examples/four-chairs/B16/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p04.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p05.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p06.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p07.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p08.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p09.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p10.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p11.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       0,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p12.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p13.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p14.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       2,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/p15.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       0,
       2
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/four-chairs/B16/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       1,
       2
      ],
      "note": ""
     },
     {
      "src": "assets/examples/four-chairs/B16/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       2,
       2
      ],
      "note": "Keep the four chairs unchanged. Move the tiny orange elephant off the seat and place it behind the chairs in the background, partially visible between the chair backs, with a small scale."
     },
     {
      "src": "assets/examples/four-chairs/B16/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i04.jpg",
      "kind": "edit",
      "round": 5,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i05.jpg",
      "kind": "edit",
      "round": 6,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i06.jpg",
      "kind": "edit",
      "round": 7,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i07.jpg",
      "kind": "edit",
      "round": 8,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i08.jpg",
      "kind": "edit",
      "round": 9,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i09.jpg",
      "kind": "edit",
      "round": 10,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i10.jpg",
      "kind": "edit",
      "round": 11,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i11.jpg",
      "kind": "edit",
      "round": 12,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i12.jpg",
      "kind": "edit",
      "round": 13,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i13.jpg",
      "kind": "edit",
      "round": 14,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i14.jpg",
      "kind": "edit",
      "round": 15,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/four-chairs/B16/i15.jpg",
      "kind": "edit",
      "round": 16,
      "verifier": [
       2,
       2
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/four-chairs/B16/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        2,
        2
       ],
       "note": "Plan step 1 of 2: Compose the foreground with exactly four clearly visible chairs across the lower front of the scene, leaving open space behind them for a later small subject."
      },
      {
       "src": "assets/examples/four-chairs/B16/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/four-chairs/B16/h0_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/four-chairs/B16/h0_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/four-chairs/B16/h0_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        2,
        2
       ],
       "note": "Plan step 2 of 2: Add a tiny orange elephant positioned behind the row of chairs, visible in the background while keeping the four foreground chairs unchanged."
      },
      {
       "src": "assets/examples/four-chairs/B16/h0_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/four-chairs/B16/h0_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        1,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/four-chairs/B16/h0_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        1,
        2
       ],
       "note": "Add a tiny orange elephant behind the row of four foreground chairs, visible in the background between or just above the chair backs, while keeping the four chairs unchanged."
      }
     ],
     [
      {
       "src": "assets/examples/four-chairs/B16/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        1,
        2
       ],
       "note": "Plan step 1 of 2: Compose the foreground with exactly four clearly visible chairs across the lower front of the scene, leaving open space behind them for a later small subject."
      },
      {
       "src": "assets/examples/four-chairs/B16/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        2,
        2
       ],
       "note": "Preserve the four clearly visible chairs in the foreground exactly as they are. Replace the large elephant with a tiny orange elephant positioned behind the chairs in the background, centered slightly right of middle. Make the elephant clearly much smaller than the chairs and fully consistent with being behind them; keep the rest of the scene unchanged."
      },
      {
       "src": "assets/examples/four-chairs/B16/h1_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/four-chairs/B16/h1_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/four-chairs/B16/h1_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        2,
        2
       ],
       "note": "Plan step 2 of 2: Add a tiny orange elephant positioned behind the row of chairs, visible in the background while keeping the four foreground chairs unchanged."
      },
      {
       "src": "assets/examples/four-chairs/B16/h1_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/four-chairs/B16/h1_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/four-chairs/B16/h1_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        2,
        2
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 1,
     "IR": 1,
     "H": [
      0,
      4
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/four-chairs/B16/final_p.jpg",
      "judge": [
       1,
       2
      ]
     },
     "IR": {
      "src": "assets/examples/four-chairs/B16/final_ir.jpg",
      "judge": [
       2,
       2
      ]
     },
     "H": {
      "src": "assets/examples/four-chairs/B16/final_h.jpg",
      "judge": [
       2,
       2
      ]
     }
    },
    "questions": [
     "Are there four chairs in the foreground?",
     "Is there a tiny orange elephant behind the chairs?"
    ],
    "answers": {
     "P": [
      1,
      0
     ],
     "IR": [
      1,
      1
     ],
     "H": [
      1,
      1
     ]
    }
   }
  }
 },
 {
  "slug": "chicken",
  "prompt": "A tiny chicken stands near a cow.",
  "tag": "simple",
  "budgets": {
   "4": {
    "plan": [
     "Create a simple scene showing a tiny chicken standing close beside a cow, with both fully visible and clearly near each other."
    ],
    "P": [
     {
      "src": "assets/examples/chicken/B04/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B04/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B04/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B04/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/chicken/B04/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B04/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B04/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B04/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/chicken/B04/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 1: Create a simple scene showing a tiny chicken standing close beside a cow, with both fully visible and clearly near each other."
      },
      {
       "src": "assets/examples/chicken/B04/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/chicken/B04/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 1: Create a simple scene showing a tiny chicken standing close beside a cow, with both fully visible and clearly near each other."
      },
      {
       "src": "assets/examples/chicken/B04/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 0,
     "IR": 0,
     "H": [
      0,
      0
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/chicken/B04/final_p.jpg",
      "judge": [
       4,
       4
      ]
     },
     "IR": {
      "src": "assets/examples/chicken/B04/final_ir.jpg",
      "judge": [
       4,
       4
      ]
     },
     "H": {
      "src": "assets/examples/chicken/B04/final_h.jpg",
      "judge": [
       4,
       4
      ]
     }
    },
    "questions": [
     "Is there a chicken in the image?",
     "Is the chicken small in size?",
     "Is there a cow in the image?",
     "Is the chicken near the cow?"
    ],
    "answers": {
     "P": [
      1,
      1,
      1,
      1
     ],
     "IR": [
      1,
      1,
      1,
      1
     ],
     "H": [
      1,
      1,
      1,
      1
     ]
    }
   },
   "16": {
    "plan": [
     "Draw a clear cow on one side of the scene, leaving open space nearby for another animal.",
     "Add a tiny chicken in the open space close to the cow, making the chicken clearly much smaller and visibly near the cow."
    ],
    "P": [
     {
      "src": "assets/examples/chicken/B16/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p04.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p05.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p06.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p07.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p08.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p09.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p10.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p11.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p12.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p13.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p14.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/p15.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/chicken/B16/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/chicken/B16/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i04.jpg",
      "kind": "edit",
      "round": 5,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i05.jpg",
      "kind": "edit",
      "round": 6,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i06.jpg",
      "kind": "edit",
      "round": 7,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i07.jpg",
      "kind": "edit",
      "round": 8,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i08.jpg",
      "kind": "edit",
      "round": 9,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i09.jpg",
      "kind": "edit",
      "round": 10,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i10.jpg",
      "kind": "edit",
      "round": 11,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i11.jpg",
      "kind": "edit",
      "round": 12,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i12.jpg",
      "kind": "edit",
      "round": 13,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i13.jpg",
      "kind": "edit",
      "round": 14,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i14.jpg",
      "kind": "edit",
      "round": 15,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/chicken/B16/i15.jpg",
      "kind": "edit",
      "round": 16,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/chicken/B16/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 2: Draw a clear cow on one side of the scene, leaving open space nearby for another animal."
      },
      {
       "src": "assets/examples/chicken/B16/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h0_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h0_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h0_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 2 of 2: Add a tiny chicken in the open space close to the cow, making the chicken clearly much smaller and visibly near the cow."
      },
      {
       "src": "assets/examples/chicken/B16/h0_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h0_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h0_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/chicken/B16/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 2: Draw a clear cow on one side of the scene, leaving open space nearby for another animal."
      },
      {
       "src": "assets/examples/chicken/B16/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h1_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h1_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        3,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h1_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 2 of 2: Add a tiny chicken in the open space close to the cow, making the chicken clearly much smaller and visibly near the cow."
      },
      {
       "src": "assets/examples/chicken/B16/h1_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h1_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/chicken/B16/h1_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 0,
     "IR": 0,
     "H": [
      0,
      4
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/chicken/B16/final_p.jpg",
      "judge": [
       4,
       4
      ]
     },
     "IR": {
      "src": "assets/examples/chicken/B16/final_ir.jpg",
      "judge": [
       4,
       4
      ]
     },
     "H": {
      "src": "assets/examples/chicken/B16/final_h.jpg",
      "judge": [
       4,
       4
      ]
     }
    },
    "questions": [
     "Is there a chicken in the image?",
     "Is the chicken small in size?",
     "Is there a cow in the image?",
     "Is the chicken near the cow?"
    ],
    "answers": {
     "P": [
      1,
      1,
      1,
      1
     ],
     "IR": [
      1,
      1,
      1,
      1
     ],
     "H": [
      1,
      1,
      1,
      1
     ]
    }
   }
  }
 },
 {
  "slug": "doll",
  "prompt": "A screwdriver is placed next to a doll on a plain surface.",
  "tag": "simple",
  "budgets": {
   "4": {
    "plan": [
     "Create a simple scene on a plain, uncluttered surface with a doll and a screwdriver placed clearly next to each other."
    ],
    "P": [
     {
      "src": "assets/examples/doll/B04/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B04/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B04/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B04/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/doll/B04/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B04/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B04/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B04/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/doll/B04/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 1: Create a simple scene on a plain, uncluttered surface with a doll and a screwdriver placed clearly next to each other."
      },
      {
       "src": "assets/examples/doll/B04/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/doll/B04/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 1: Create a simple scene on a plain, uncluttered surface with a doll and a screwdriver placed clearly next to each other."
      },
      {
       "src": "assets/examples/doll/B04/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 0,
     "IR": 0,
     "H": [
      0,
      0
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/doll/B04/final_p.jpg",
      "judge": [
       4,
       4
      ]
     },
     "IR": {
      "src": "assets/examples/doll/B04/final_ir.jpg",
      "judge": [
       4,
       4
      ]
     },
     "H": {
      "src": "assets/examples/doll/B04/final_h.jpg",
      "judge": [
       4,
       4
      ]
     }
    },
    "questions": [
     "Is there a screwdriver in the image?",
     "Is there a doll in the image?",
     "Is the screwdriver next to the doll?",
     "Is the surface plain?"
    ],
    "answers": {
     "P": [
      1,
      1,
      1,
      1
     ],
     "IR": [
      1,
      1,
      1,
      1
     ],
     "H": [
      1,
      1,
      1,
      1
     ]
    }
   },
   "16": {
    "plan": [
     "Create a simple plain surface filling the scene, with open space reserved near the center for two small objects to be added later.",
     "Place a doll on the plain surface and position a screwdriver immediately next to it, both clearly visible and resting on the surface."
    ],
    "P": [
     {
      "src": "assets/examples/doll/B16/p00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p01.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p02.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p03.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p04.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p05.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p06.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p07.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p08.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p09.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p10.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p11.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p12.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p13.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p14.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/p15.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     }
    ],
    "IR": [
     {
      "src": "assets/examples/doll/B16/i00.jpg",
      "kind": "sample",
      "round": 1,
      "verifier": [
       4,
       4
      ],
      "note": ""
     },
     {
      "src": "assets/examples/doll/B16/i01.jpg",
      "kind": "edit",
      "round": 2,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i02.jpg",
      "kind": "edit",
      "round": 3,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i03.jpg",
      "kind": "edit",
      "round": 4,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i04.jpg",
      "kind": "edit",
      "round": 5,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i05.jpg",
      "kind": "edit",
      "round": 6,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i06.jpg",
      "kind": "edit",
      "round": 7,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i07.jpg",
      "kind": "edit",
      "round": 8,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i08.jpg",
      "kind": "edit",
      "round": 9,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i09.jpg",
      "kind": "edit",
      "round": 10,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i10.jpg",
      "kind": "edit",
      "round": 11,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i11.jpg",
      "kind": "edit",
      "round": 12,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i12.jpg",
      "kind": "edit",
      "round": 13,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i13.jpg",
      "kind": "edit",
      "round": 14,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i14.jpg",
      "kind": "edit",
      "round": 15,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     },
     {
      "src": "assets/examples/doll/B16/i15.jpg",
      "kind": "edit",
      "round": 16,
      "verifier": [
       4,
       4
      ],
      "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
     }
    ],
    "H": [
     [
      {
       "src": "assets/examples/doll/B16/h0_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 2: Create a simple plain surface filling the scene, with open space reserved near the center for two small objects to be added later."
      },
      {
       "src": "assets/examples/doll/B16/h0_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h0_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h0_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h0_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 2 of 2: Place a doll on the plain surface and position a screwdriver immediately next to it, both clearly visible and resting on the surface."
      },
      {
       "src": "assets/examples/doll/B16/h0_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h0_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h0_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ],
     [
      {
       "src": "assets/examples/doll/B16/h1_00.jpg",
       "kind": "build",
       "round": 1,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 1 of 2: Create a simple plain surface filling the scene, with open space reserved near the center for two small objects to be added later."
      },
      {
       "src": "assets/examples/doll/B16/h1_01.jpg",
       "kind": "edit",
       "round": 2,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h1_02.jpg",
       "kind": "edit",
       "round": 3,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h1_03.jpg",
       "kind": "edit",
       "round": 4,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h1_04.jpg",
       "kind": "build",
       "round": 5,
       "verifier": [
        4,
        4
       ],
       "note": "Plan step 2 of 2: Place a doll on the plain surface and position a screwdriver immediately next to it, both clearly visible and resting on the surface."
      },
      {
       "src": "assets/examples/doll/B16/h1_05.jpg",
       "kind": "edit",
       "round": 6,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h1_06.jpg",
       "kind": "edit",
       "round": 7,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      },
      {
       "src": "assets/examples/doll/B16/h1_07.jpg",
       "kind": "edit",
       "round": 8,
       "verifier": [
        4,
        4
       ],
       "note": "The critic found nothing left to fix; the fixed budget still spends this call on a light in-place edit."
      }
     ]
    ],
    "best": {
     "P": 0,
     "IR": 0,
     "H": [
      0,
      4
     ]
    },
    "finals": {
     "P": {
      "src": "assets/examples/doll/B16/final_p.jpg",
      "judge": [
       4,
       4
      ]
     },
     "IR": {
      "src": "assets/examples/doll/B16/final_ir.jpg",
      "judge": [
       4,
       4
      ]
     },
     "H": {
      "src": "assets/examples/doll/B16/final_h.jpg",
      "judge": [
       4,
       4
      ]
     }
    },
    "questions": [
     "Is there a screwdriver in the image?",
     "Is there a doll in the image?",
     "Is the screwdriver next to the doll?",
     "Is the surface plain?"
    ],
    "answers": {
     "P": [
      1,
      1,
      1,
      1
     ],
     "IR": [
      1,
      1,
      1,
      1
     ],
     "H": [
      1,
      1,
      1,
      1
     ]
    }
   }
  }
 }
];
