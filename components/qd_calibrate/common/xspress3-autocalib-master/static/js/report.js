require.config({
  paths: {
    underscore: 'vendor/underscore.min',
    backbone: 'vendor/backbone/backbone',
    marionette: 'vendor/backbone/backbone.marionette',
    'backbone.paginator': 'vendor/backbone/backbone.paginator',
    'backbone-validation': 'vendor/backbone/backbone-validation',
    backgrid: 'vendor/backbone/backgrid',
    'backgrid-paginator': 'vendor/backbone/backgrid-paginator',
    
    
    'jquery': 'vendor/jquery/jquery-1.9.1.min',

    plotly: 'vendor/plotly-latest.min',
    'pako-inflate': 'vendor/pako_inflate',
    untar: 'vendor/untar',

  },
    
  shim: {
    config: {
        exports: 'config',
    },

    underscore: {
        exports: '_'
    },
    

    
    //Backbone  + plugins
    backbone: {
      exports: 'Backbone',
        deps: ['jquery', 'underscore']
    },
    marionette: {
      exports: 'Backbone.Marionette',
        deps: ['backbone']
    },
    'backbone.paginator': {
      exports: 'Backbone.PagableCollection',
        deps: ['backbone']
    },

    
    backgrid: {
      exports: 'Backgrid',
        deps: ['backbone']
    },

    'backgrid-paginator': {
      exports: 'Backgrid.Extension.Paginator',
        deps: ['backgrid']
    },
    
  },
});

require(['reportapp'], function(app) {
  "use strict"
  app.start()
})
