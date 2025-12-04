define(['backbone.paginator', 'models/savedmca'], function(PageableCollection, SavedMCA) {

    return PageableCollection.extend({
        url: '/mca/list',

        model: SavedMCA,
        mode: 'client',

        comparator: 'timestamp',
                                      
        state: {
            pageSize: 9999,
        },
    })
  
})