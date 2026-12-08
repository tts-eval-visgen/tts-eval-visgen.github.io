window.PERSIST = [
 {
  "slug": "broccoli",
  "label": "heart-shaped broccoli",
  "prompt": "A graffiti-styled image features a rectangle-shaped textbook with a fluffy texture and a heart-shaped broccoli.",
  "questions": [
   "Is there a rectangle-shaped textbook in the image?",
   "Does the textbook have a fluffy texture?",
   "Is there a heart-shaped broccoli in the image?"
  ],
  "shared": 2,
  "samples": [
   {
    "src": "assets/persist/broccoli/s00.jpg",
    "checks": [
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/broccoli/s01.jpg",
    "checks": [
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/broccoli/s02.jpg",
    "checks": [
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/broccoli/s03.jpg",
    "checks": [
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/broccoli/s04.jpg",
    "checks": [
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/broccoli/s05.jpg",
    "checks": [
     1,
     1,
     0
    ]
   }
  ],
  "chain": [
   {
    "src": "assets/persist/broccoli/h00.jpg",
    "checks": [
     1,
     1,
     0
    ],
    "edit": ""
   },
   {
    "src": "assets/persist/broccoli/h01.jpg",
    "checks": [
     1,
     1,
     1
    ],
    "edit": "Change the broccoli in the image to be heart-shaped while maintaining its green color and fluffy texture."
   }
  ]
 },
 {
  "slug": "duck",
  "label": "metallic duck",
  "prompt": "The image is an abstract ink drawing featuring a pink glass-textured screwdriver and a metallic-textured duck.",
  "questions": [
   "Is there a screwdriver in the image?",
   "Is the screwdriver pink?",
   "Does the screwdriver have a glass texture?",
   "Is there a duck in the image?",
   "Does the duck have a metallic texture?"
  ],
  "shared": 4,
  "samples": [
   {
    "src": "assets/persist/duck/s00.jpg",
    "checks": [
     1,
     1,
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/duck/s01.jpg",
    "checks": [
     1,
     1,
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/duck/s02.jpg",
    "checks": [
     1,
     1,
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/duck/s03.jpg",
    "checks": [
     1,
     1,
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/duck/s04.jpg",
    "checks": [
     1,
     1,
     1,
     1,
     0
    ]
   },
   {
    "src": "assets/persist/duck/s05.jpg",
    "checks": [
     1,
     1,
     1,
     1,
     0
    ]
   }
  ],
  "chain": [
   {
    "src": "assets/persist/duck/h00.jpg",
    "checks": [
     1,
     1,
     1,
     1,
     0
    ],
    "edit": ""
   },
   {
    "src": "assets/persist/duck/h01.jpg",
    "checks": [
     1,
     1,
     0,
     1,
     1
    ],
    "edit": "Enhance the duck in the image to give it a metallic texture, while keeping the rest of the image the same."
   },
   {
    "src": "assets/persist/duck/h02.jpg",
    "checks": [
     1,
     1,
     1,
     1,
     1
    ],
    "edit": "Enhance the screwdriver in the image to give it a glass texture, while keeping the rest of the image the same."
   }
  ]
 }
];
